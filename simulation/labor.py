"""Labour: a capacity every agent has, sold each step in a labour market.

Labour is never stored. Each step every agent can work up to its labour capacity
(``labor_capacity``, scaled by its efficiency). Owners first use their own labour
on their own assets; the rest of their assets' jobs are offered to the market.
Every other agent offers part of its capacity (more when it needs money more).
The market then clears once per step: employers hire the cheapest workers first
and pay cash; the government may hire some of what is left with new money. Any
capacity nobody buys is simply lost. Hired labour goes straight into the
employer's assets that step.

Agent efficiency, wellbeing and need (the "labour capacity" module)
- efficiency = 1 - sum(weight[n] x need level n) - depression penalty, kept within
  [min_efficiency, 1]. It scales how much labour the agent can actually give.
- wellbeing = 1 - weighted average of its needs - depression penalty, in [0, 1].
- general need (for a job) = money_weight x how far its money is below a cushion of
  comfort_steps steps' cost of living + (1 - money_weight) x how pressing its needs
  are. Higher need -> it offers more of its capacity (labour supply) and asks less.
- willingness = participation_floor + (1 - participation_floor) x general need:
  the share of its free capacity it offers.
- asking wage = market wage x (1 + bargaining_spread x (wellbeing - general need)):
  agents who are well and don't need money ask more; desperate agents accept less.

Market wage
- base = labor_share x value one unit of labour produces (units per labour x price
  of the good, averaged over the jobs on offer).
- pressure = ((labour wanted + 1) / (capacity offered + 1)) ** price_elasticity[labor]:
  more capacity for the same jobs lowers the wage; more jobs raise it.
- the wage multiplier moves price_adjust_speed of the way toward the pressure each
  step, kept within [price_floor, price_cap]; wage = base x multiplier. With fixed
  prices the wage is fixed_prices[labor].
"""
import math
from itertools import islice

# Days of sales revenue the base wage looks back over (see base_wage).
REVENUE_DAYS = 30


from . import economy, penalties
from .policies import deliver_public_services

from .rules import NEEDS as NEEDS_FOR_WELLBEING
from .rules import Rules as _Rules

# Job matching: the employer id of public jobs (public works, public services).
GOV_EMPLOYER = -1


def can_hire_public(worker, matched, kept=()):
    """Can the government hire this worker today? Always without job matching. With it: its own public
    workers, job seekers who found a job today, and workers whose own employer had no work for them
    today (a day's public work: they keep their job)."""
    if matched is None:
        return True
    if worker.employer_id is None:
        return worker in matched
    return worker.employer_id == GOV_EMPLOYER or worker not in kept


# What each good relieves in the full catalog (for subsistence goods missing from a game).
_FULL = _Rules.from_dict({"housing_enabled": False})
CATALOG_NEED = {g: _FULL.need_of(g) for g in _FULL.active_goods}
CATALOG_RELIEF = {(g, n): _FULL.relief(g, n) for g in _FULL.active_goods for n in _FULL.consumer_needs}


def need_drag(level, rules):
    """How much of a need's weight counts as drag: 0 below rules.efficiency_onset, rising to 1 at 1.0."""
    onset = getattr(rules, "efficiency_onset", 0.0)
    return max(0.0, level - onset) / (1 - onset) if onset < 1 else 0.0


def efficiency(agent, rules):
    drag = sum(rules.efficiency_weights.get(n, 0) * need_drag(getattr(agent, n), rules) for n in NEEDS_FOR_WELLBEING)
    if agent.depressed:
        drag += rules.depression_penalty
    return min(1.0, max(rules.min_efficiency, 1 - drag))


# Causes of lost labour, in the order the breakdown shows them.
LOSS_CAUSES = ("hunger", "thirst", "sleep", "health", "energy", "shelter", "boredom", "depression")


def capacity_losses(agent, rules):
    """{cause: units of labour lost today} explaining labor_capacity - capacity_now.

    capacity_now = labor_capacity x efficiency x penalty factor. The efficiency loss,
    labor_capacity x (1 - efficiency), is shared out in proportion to each need's drag
    (weight x level, plus the depression penalty); when efficiency sits at its floor the shares are
    scaled down to the loss that actually happened. The penalty loss, labor_capacity x efficiency
    x (1 - factor), is shared in proportion to the log of each penalty's factor (factors multiply,
    so logs add); a critically ill agent's whole remaining capacity is lost to health."""
    base = agent.labor_capacity
    out = {}
    drags = {n: rules.efficiency_weights.get(n, 0) * need_drag(getattr(agent, n), rules) for n in NEEDS_FOR_WELLBEING}
    if agent.depressed:
        drags["depression"] = rules.depression_penalty
    drag = sum(v for v in drags.values() if v > 0)
    eff = efficiency(agent, rules)
    eff_loss = base * (1 - eff)
    if drag > 0 and eff_loss > 0:
        for n, v in drags.items():
            if v > 0:
                out[n] = out.get(n, 0.0) + eff_loss * v / drag
    factors = penalties.labor_factors(agent, rules)
    pen_loss = base * eff * (1 - penalties.labor_factor(agent, rules))
    if pen_loss > 0:
        if any(f <= 0 for f in factors.values()):
            out["health"] = out.get("health", 0.0) + pen_loss
        else:
            logs = {n: -math.log(f) for n, f in factors.items() if f < 1}
            total = sum(logs.values())
            for n, v in logs.items():
                out[n] = out.get(n, 0.0) + pen_loss * v / total
    return out


def labour_breakdown(world):
    """Where the day's labour went, in units: capacity lost to unmet needs (gross, by cause:
    lost_by), used in their own businesses, hired by firms, hired by the government, used in
    autonomous production, offered but not hired (looking for work), and not offered. These add up
    to the agents' full capacity plus survival_extra: work beyond what penalties leave (only with
    survival_effort above 1), reported separately so it never hides the loss."""
    rules = world.rules
    lost = {c: 0.0 for c in LOSS_CAUSES}
    out = {"full_capacity": 0.0, "lost": 0.0, "own_business": 0.0, "hired_private": 0.0, "hired_public": 0.0,
           "autonomous": 0.0, "looking": 0.0, "not_offered": 0.0, "survival_extra": 0.0}
    sick = 0
    for a in world.agents:
        out["full_capacity"] += a.labor_capacity
        for c, v in capacity_losses(a, rules).items():
            lost[c] = lost.get(c, 0.0) + v
        public = a.employers.get("Government", 0.0) if a.employers else 0.0
        own = getattr(a, "own_labor", 0.0)
        auto = getattr(a, "subsistence_labor", 0.0)
        out["own_business"] += own
        out["hired_public"] += public
        out["hired_private"] += max(0.0, a.labor_sold - public)
        used = own + a.labor_sold + auto
        extra = max(0.0, used - a.capacity_now)
        out["survival_extra"] += extra
        out["autonomous"] += auto
        left = max(0.0, a.capacity_now - used)
        looking = min(left, max(0.0, a.offered - a.labor_sold))
        out["looking"] += looking
        out["not_offered"] += left - looking
        if penalties.labor_factors(a, rules).get("health") is not None:
            sick += 1
    out["lost"] = sum(lost.values())       # gross: everything unmet needs took away
    # (Parts add up to full_capacity + survival_extra: survival effort beyond what penalties leave
    # is extra work, shown on its own, never netted against the loss.)
    return {"breakdown": {k: round(v, 3) for k, v in out.items()},
            "lost_by": {k: round(v, 3) for k, v in lost.items()}, "workers_sick": sick}


def wellbeing(agent, rules):
    weights = rules.efficiency_weights
    total = sum(weights.values()) or 1
    level = sum(weights.get(n, 0) * getattr(agent, n) for n in NEEDS_FOR_WELLBEING) / total
    if agent.depressed:
        level += rules.depression_penalty
    return min(1.0, max(0.0, 1 - level))


def cost_of_living(agent, prices, rules):
    """Money per step the agent would spend buying all the goods it uses."""
    return economy.living_cost(agent, prices, rules)


def general_need(agent, prices, rules):
    """How much the agent needs a job, 0..1: short of money and/or pressing needs."""
    cushion = rules.comfort_steps * cost_of_living(agent, prices, rules)
    money_short = min(1.0, max(0.0, 1 - economy.money_of(agent) / cushion)) if cushion > 0 else 0.0
    pressing = max((getattr(agent, n) for n in rules.consumer_needs), default=0.0)
    return rules.money_weight * money_short + (1 - rules.money_weight) * pressing


def skill(agent, good, rules):
    """How many units of labour one unit of this agent's time is worth in ``good``'s industry
    (specialization): 1 + (skill_max - 1) x (1 - e^(-experience / skill_scale)). Learning with
    diminishing returns, up to skill_max (2x by default)."""
    if not rules.specialization_enabled or good is None:
        return 1.0
    xp = agent.experience.get(good, 0.0)
    return 1.0 + (rules.skill_max - 1.0) * (1.0 - math.exp(-xp / rules.skill_scale)) if xp > 0 else 1.0


def autonomous_factor(agent, rules, good=None):
    """Share of its starting productivity in autonomous production the agent keeps: specialised
    workers lose the knack of fending for themselves in unrelated goods, down to auto_skill_floor
    (5%) as their experience in other industries grows (same learning curve as skill)."""
    if not rules.specialization_enabled:
        return 1.0
    xp = sum(v for k, v in agent.experience.items() if good is None or k != good)
    if xp <= 0:
        return 1.0
    learned = 1.0 - math.exp(-xp / rules.skill_scale)
    return 1.0 - (1.0 - rules.auto_skill_floor) * learned


class LaborMarket:
    def __init__(self):
        self.multiplier = 1.0
        self.wage = 0.0
        self.stats = self._empty_stats()
        # Wages earned and not yet paid (weekly or monthly pay): {(employer id, worker id): money}.
        self.payroll = {}
        self.paid_last = 0.0      # wages paid on the latest payday
        self.reservation = 0.0    # the reservation wage (see reservation_wage)
        self.unpaid_last = 0.0    # ... and what employers couldn't pay then (arrears)
        self.wage_streak_dir = 0  # +1 upward pressure, -1 downward pressure, 0 neutral
        self.wage_streak_days = 0 # consecutive days with pressure in the same direction
        self.contracts = []       # active employment contracts: {employer_id, worker_id, units, wage, good, end_tick}
        self.severance_total = 0.0

    @staticmethod
    def pay_days(world):
        """Days between paydays under the government's pay law (1 = paid every day)."""
        period = world.government.pay_period
        return {"weekly": 7, "monthly": world.rules.month_steps}.get(period, 1)

    def owed_by(self, agent_id):
        return sum(v for (e, _), v in self.payroll.items() if e == agent_id)

    def owed_to(self, agent_id):
        return sum(v for (_, w), v in self.payroll.items() if w == agent_id)

    def payday(self, world):
        """Employers pay the wages earned since the last payday; the salary tax is withheld from
        each payment. What an employer can't pay stays owed (arrears) until the next payday. Wages
        owed by or to an agent that died are lost."""
        gov = world.government
        by_employer = {}
        for (e, w), owed in self.payroll.items():
            by_employer.setdefault(e, []).append((w, owed))
        self.payroll, paid, unpaid = {}, 0.0, 0.0
        for e, lines in by_employer.items():
            employer = world.agent_by_id(e)
            if employer is None:
                continue
            total = sum(o for _, o in lines)
            if employer.company_cash:
                economy.draw_company_cash(employer, total)
            if employer.deposits and employer.money < total:
                world.banking.cash_up(employer, total)
            for w, owed in lines:
                worker = world.agent_by_id(w)
                if worker is None:
                    continue
                pay = min(owed, max(0.0, employer.money))
                if pay > 0:
                    employer.money -= pay
                    tax = gov.tax("wage", pay)
                    gov.collect("wage", tax)
                    worker.money += pay - tax
                    economy.earn(worker, pay - tax, "wages", gross=pay)
                    paid += pay
                if owed - pay > 1e-9:
                    self.payroll[(e, w)] = owed - pay
                    unpaid += owed - pay
        self.paid_last, self.unpaid_last = paid, unpaid
        if unpaid > 0.01:
            world.log(f"Payday: {paid:,.2f} of wages paid, {unpaid:,.2f} owed by employers short of cash")

    @staticmethod
    def _empty_stats():
        return {"capacity": 0.0, "own_use": 0.0, "offered": 0.0, "wanted": 0.0, "hired": 0.0,
                "wanted_full": 0.0, "job_capacity": 0.0, "jobs_funded": 0.0,
                "gov_hired": 0.0, "benefits": 0.0, "subsistence": 0.0,
                "subsistence_agents": 0, "subsistence_units": 0.0, "chose_autonomy": 0, "unused": 0.0, "withheld": 0.0, "idle": 0.0, "hires": 0, "workers_hired": 0, "base_wage": 0.0, "pressure": 1.0,
                # job matching: jobs ended, workers laid off, job seekers hired, and the market's tightness
                "separations": 0, "layoffs": 0, "new_hires": 0, "job_moves": 0, "vacancies": 0.0, "seeking": 0.0, "job_seekers": 0,
                "tightness": 0.0, "job_finding_month": 0.0, "found_job": 0}

    def base_wage(self, world, prices, jobs):
        """labor_share x value added by one unit of labour (output minus the inputs it used),
        weighted by the jobs on offer."""
        rules = world.rules
        weights = {g: jobs.get(g, 0) for g in world.rules.active_goods}
        if sum(weights.values()) <= 0:
            weights = {g: 1 for g in world.rules.active_goods}
        value = sum(w * world.productivity_now[g] * world.value_added(g, prices)
                    for g, w in weights.items()) / sum(weights.values())
        # Firms can only pay out of what they actually sell: once there is a month of history, a
        # unit of labour is worth at most the sales revenue per unit of labour worked.
        hist = world.recorder.history
        h = list(islice(hist, max(0, len(hist) - REVENUE_DAYS), None))
        worked = sum(s["labor_used"] for s in h)
        if len(h) >= 3 and worked > 0:
            value = min(value, sum(s["income_sources"]["goods"] for s in h) / worked)
        return rules.labor_share * value

    def reservation_wage(self, world, prices):
        """What a unit of labour makes in autonomous production (the best of its goods at today's
        prices): the least anyone works for. 0 without autonomous production."""
        rules = world.rules
        if not (rules.subsistence_enabled and rules.industries_enabled) or rules.price_mode == "cost":
            # (With cost prices every price is proportional to the wage, so a floor tied to the
            # price of water either never binds or lifts wages without end.)
            return 0.0
        return max((rate * prices.get(g, 0.0) for g, rate in self.subsistence_options(rules)), default=0.0)

    def clear(self, world):
        """Run this step's labour market. Sets agent.labor_available and labour flows."""
        from .modules.invest import cash_needed  # local import: invest imports economy, not labor
        rules = world.rules
        prices = world.current_prices(include_labor=False)
        stats = self._empty_stats()
        period = self.pay_days(world)
        if self.payroll and (period == 1 or world.tick % period == 0):
            self.payday(world)                 # wages earned since the last payday
        owed = {}
        for (e, _), v in self.payroll.items():
            owed[e] = owed.get(e, 0.0) + v
        offers, employers, jobs_by_good = [], [], {}

        for a in world.agents:
            a.efficiency = efficiency(a, rules)
            a.wellbeing = wellbeing(a, rules)
            a.job_need = general_need(a, prices, rules)
            # Unmet needs cut what it can give (hungry, tired, sick, cold, depressed: penalties.py).
            a.capacity_now = a.labor_capacity * a.efficiency * penalties.labor_factor(a, rules)
            # Jobs its industries can actually use: secondary ones only as far as their inputs go.
            jobs = {g: world.usable_jobs(a, g) for g in a.assets if g in economy.GOODS}
            # The industry it hires for (and learns in): the one with the most jobs.
            a.main_good = max(jobs, key=jobs.get) if jobs and max(jobs.values()) > 0 else None
            a.labor_need = sum(jobs.values())
            a.output_capacity = {g: world.asset_output(g, s) for g, s in a.assets.items() if g in economy.GOODS}
            # Inputs are bought for what the plant expects to sell (its share of the market's demand,
            # stock-outs included), not for full capacity: a half-idle plant holding a month of
            # full-speed inputs let perishable ones (electricity, herbs) rot unsold in its store.
            a.input_plan = {g: min(world.planned_output(g, s), world.expected_sales(g, s))
                            for g, s in a.assets.items() if g in economy.GOODS}
            for g, j in jobs.items():
                jobs_by_good[g] = jobs_by_good.get(g, 0) + j
            own_skill = skill(a, a.main_good, rules) if a.main_good else 1.0
            own = min(a.capacity_now, a.labor_need / own_skill) if own_skill > 0 else 0.0
            own_effective = own * own_skill
            a.labor_available = own_effective
            a.own_labor = own
            if own > 0 and a.main_good and rules.specialization_enabled:
                a.experience[a.main_good] = a.experience.get(a.main_good, 0.0) + own
            a.labor_sold = 0.0
            a.labor_bought = 0.0
            a.employers = {}
            stats["capacity"] += a.capacity_now
            stats["own_use"] += own
            a.flow["labor_made"] += a.capacity_now
            a.flow["labor_used"] += own_effective
            free = a.capacity_now - own
            a.offered = free * (rules.participation_floor + (1 - rules.participation_floor) * a.job_need)
            # Fewer than labor_offer_months of living costs left (money + goods for its needs):
            # it looks for work with all the labour it can spare.
            if rules.labor_offer_months > 0:
                a.months_left = economy.months_covered(a, prices, rules)
                if a.months_left < rules.labor_offer_months:
                    a.offered = free
            # Job or autonomy? It stays out of the job market only if making its most urgent need's
            # good itself relieves more per unit of labour than the wage would buy.
            a.prefers_autonomy = False
            if (rules.job_choice_enabled and a.offered > 1e-9 and rules.subsistence_enabled
                    and rules.industries_enabled and self.wage > 0):
                choice = self.autonomy_vs_job(a, world, prices)
                if choice and choice[0] > choice[1]:
                    a.prefers_autonomy = True
                    a.offered = 0.0
                    stats["chose_autonomy"] = stats.get("chose_autonomy", 0) + 1
            if a.offered > 1e-9:
                offers.append(a)
            if a.labor_need - own > 1e-9:
                employers.append(a)
        stats["offered"] = sum(a.offered for a in offers)
        stats["job_capacity"] = sum(a.labor_need for a in world.agents)
        stats["wanted_full"] = sum(a.labor_need - a.labor_available for a in employers)

        base = self.base_wage(world, prices, jobs_by_good)
        # What employers actually want to hire is what they can pay for (at last step's wage),
        # not everything their assets could employ: unfunded jobs don't push wages up.
        ref_wage = self.wage if self.wage > 0 else base
        # A wage subsidy pays part of every wage: employers can afford more labour with the same cash.
        if world.government.enabled and world.government.wage_subsidy > 0:
            ref_wage *= 1 - world.government.wage_subsidy
        # (Company cash pays wages too; wages already owed don't.)
        stats["wanted"] = sum(
            min(e.labor_need - e.labor_available,
                max(0.0, economy.money_of(e) + e.company_cash - cash_needed(e, prices, rules) - owed.get(e.id, 0.0))
                / ref_wage if ref_wage > 0 else 0.0)
            for e in employers)
        stats["jobs_funded"] = stats["own_use"] + stats["wanted"]
        # Job search and matching: who keeps a job, who loses one, which job seekers find one today.
        matched = self.match_workers(world, offers, stats) if rules.job_matching_enabled else None
        kept = set()      # (job matching) workers who worked for their employer today
        self._matched, self._kept = matched, kept     # (public jobs hire through the same matching)

        # Market wage.
        pressure = economy.demand_pressure(stats["wanted"], stats["offered"], economy.LABOR, rules)
        if rules.price_mode == "fixed":
            self.multiplier, base = 1.0, rules.fixed_prices[economy.LABOR]
        elif rules.demand_pricing_enabled:
            target = min(max(pressure, rules.price_floor), rules.price_cap)
            self.multiplier += rules.price_adjust_speed * (target - self.multiplier)
        else:
            self.multiplier = 1.0
        if rules.wage_rule == "phillips" and self.wage > 0 and rules.price_mode != "fixed":
            # Wage Phillips curve (see rules.wage_rule): yearly growth = indexation x expected
            # inflation + slope x labour-market gap, slower downward, within the cap.
            gap = (stats["wanted"] - stats["offered"]) / max(stats["offered"], stats["wanted"], 1e-9)
            if matched is not None:
                # With job matching the wage reads tightness: vacancies against job seekers.
                v, u = stats["vacancies"], stats["seeking"]
                gap = (v - u) / max(v, u, 1e-9)
            gap = max(-1.0, min(1.0, gap))
            pull = rules.phillips_slope * (gap if gap > 0 else gap * (1 - rules.wage_down_rigidity))
            expected = world.expected_inflation if rules.expectations_enabled else 0.0
            yearly = max(-rules.wage_growth_cap, min(rules.wage_growth_cap, rules.wage_indexation * expected + pull))
            wage = self.wage * (1 + yearly) ** (1 / max(1, world.year_steps()))
            self.wage_streak_dir = 1 if gap > 1e-6 else (-1 if gap < -1e-6 else 0)
            stats["wage_gap"], stats["wage_growth_year"] = gap, yearly
        elif rules.wage_adjust_speed > 0 and self.wage > 0 and rules.price_mode != "fixed":
            # Wages follow the labour market symmetrically (excess demand or supply): starting at
            # wage_adjust_speed (or wage_down_speed) per month, doubling each consecutive month the
            # pressure persists in the same direction (2% -> 4% -> 8% ...) up to wage_speed_max.
            gap = (stats["wanted"] - stats["offered"]) / max(stats["offered"], stats["wanted"], 1e-9)
            gap = max(-1.0, min(1.0, gap))
            direction = 1 if gap > 1e-6 else (-1 if gap < -1e-6 else 0)
            if direction == 0:
                self.wage_streak_dir, self.wage_streak_days = 0, 0
            elif direction == self.wage_streak_dir:
                self.wage_streak_days += 1
            else:
                self.wage_streak_dir, self.wage_streak_days = direction, 1
            months = (self.wage_streak_days - 1) // max(1, rules.month_steps) if self.wage_streak_days else 0
            base_monthly = rules.wage_adjust_speed if gap > 0 else rules.wage_down_speed
            monthly_speed = min(rules.wage_speed_max, base_monthly * (2 ** months))
            daily_speed = (1 + monthly_speed) ** (1 / max(1, rules.month_steps)) - 1
            exp_daily = 0.0
            if rules.expectations_enabled and world.expected_inflation > 0:
                exp_daily = rules.wage_indexation * ((1 + world.expected_inflation) ** (1 / max(1, world.year_steps())) - 1)
            wage = self.wage * (1 + daily_speed * gap + exp_daily)
        else:
            wage = base * self.multiplier
        # Floors: the minimum wage (government policy) and the reservation wage (nobody works for
        # less than its labour would make it on its own, in autonomous production).
        self.reservation = self.reservation_wage(world, prices)
        self.wage = max(wage, world.government.min_wage, self.reservation)
        stats["base_wage"], stats["pressure"] = base, pressure
        stats["reservation_wage"] = self.reservation

        # Each worker's asking wage; the cheapest are hired first.
        for a in offers:
            a.asking_wage = max(world.government.min_wage, self.reservation,
                                self.wage * min(3.0, max(0.1, 1 + rules.bargaining_spread * (a.wellbeing - a.job_need))))
        offers.sort(key=lambda a: a.asking_wage)
        remaining = {a: a.offered for a in offers}
        # Honor active employment contracts first; early termination pays severance.
        stats["severance_paid"] = 0.0
        still_contracts = []
        for c in self.contracts:
            if world.tick > c["end_tick"]:
                continue
            emp = world.agent_by_id(c["employer_id"])
            wrk = world.agent_by_id(c["worker_id"])
            if emp is None or wrk is None or emp not in world.alive or wrk not in world.alive:
                continue
            rem_worker = remaining.get(wrk, 0.0)
            s = skill(wrk, c["good"], rules)
            want = max(0.0, emp.labor_need - emp.labor_available)
            need = cash_needed(emp, prices, rules)
            avail_cash = max(0.0, economy.money_of(emp) + emp.company_cash - need - owed.get(emp.id, 0.0))
            units = min(c["units"], rem_worker, want / s if s > 0 else 0.0,
                        avail_cash / c["wage"] if c["wage"] > 0 else c["units"])
            if units >= c["units"] * 0.5 and units > 1e-9:
                if emp.company_cash:
                    economy.draw_company_cash(emp, units * c["wage"])
                if emp.deposits and emp.money < need + units * c["wage"]:
                    world.banking.cash_up(emp, need + units * c["wage"])
                affordable = max(0.0, emp.money - need - owed.get(emp.id, 0.0)) / c["wage"] if c["wage"] > 0 else units
                units = min(units, affordable)
                if units > 1e-9:
                    self._hire(emp, wrk, units, c["wage"], stats, world.government,
                               self.payroll if period > 1 else None, effective=units * s, good=c["good"])
                    if matched is not None:
                        wrk.employer_id = emp.id
                        kept.add(wrk)
                    remaining[wrk] = max(0.0, rem_worker - units)
                    still_contracts.append(c)
                    continue
            # Early termination before end_tick: employer owes severance_rate x remaining contracted wages.
            rem_days = max(0, c["end_tick"] - world.tick)
            sev_rate = world.government.severance_rate
            if rem_days > 0 and sev_rate > 0:
                fee = rem_days * c["units"] * c["wage"] * sev_rate
                if emp.company_cash:
                    economy.draw_company_cash(emp, fee)
                if emp.deposits and emp.money < fee:
                    world.banking.cash_up(emp, fee)
                pay = min(fee, max(0.0, emp.money))
                if pay > 0:
                    emp.money -= pay
                    wrk.money += pay
                    economy.earn(wrk, pay, "wages", gross=pay)
                    emp.flow["wages_paid"] = emp.flow.get("wages_paid", 0.0) + pay
                    stats["severance_paid"] += pay
                    self.severance_total += pay
        self.contracts = still_contracts

        # Employers whose labour creates the most value hire first (as if they outbid the
        # others): a good that becomes scarce gets dearer, and its producers get workers first.
        # Ties (and equal values) are broken at random.
        world.rng.shuffle(employers)
        if rules.labor_priority == "value":
            employers.sort(key=lambda e: world.labor_value(e, prices), reverse=True)
        min_contract = world.government.min_contract_days
        books = []            # [employer, labour still wanted, budget, good, workers by cost per unit of work]
        for employer in employers:
            want = employer.labor_need - employer.labor_available
            need = cash_needed(employer, prices, rules)
            # Wages come out of company cash (retained earnings) first, then the owner's money.
            # Wages it already owes (weekly or monthly pay) aren't free to spend on more hiring.
            budget = max(0.0, economy.money_of(employer) + employer.company_cash - need - owed.get(employer.id, 0.0))
            if budget > 0 and employer.company_cash:
                economy.draw_company_cash(employer, min(budget, want * ref_wage * 2))
            if budget > 0 and employer.deposits:
                # Wages are paid in cash: take what's needed out of the bank.
                world.banking.cash_up(employer, need + min(budget, want * ref_wage * 2))
            budget = min(budget, max(0.0, employer.money - need - owed.get(employer.id, 0.0)))
            good = employer.main_good
            # Specialization: the cheapest labour per unit of work done in its industry first
            # (asking wage / skill), so experienced workers are hired first.
            # Workers are paid per unit of work done (their asking wage x their skill there), so the
            # price of a unit of work is each one's asking wage; at the same price the more experienced
            # worker is hired first (more work per job).
            pool = offers if not rules.specialization_enabled or good is None else sorted(
                offers, key=lambda w: (w.asking_wage, -skill(w, good, rules)))
            books.append([employer, want, budget, good, pool])

        def hire_from(book, pool):
            employer, want, budget, good, _ = book
            for worker in pool:
                if want <= 1e-9 or budget <= 1e-9:
                    break
                if worker is employer or remaining[worker] <= 1e-9:
                    continue
                s = skill(worker, good, rules)
                # Pay per unit of its time: its asking wage per unit of work x the work it does in that
                # time. (Paid per unit of time, an experienced worker did twice the work for the same
                # pay: employers kept the whole return to experience and every wage was the same.)
                pay = worker.asking_wage * s
                affordable = budget / pay if pay > 0 else remaining[worker]
                units = min(remaining[worker], want / s, affordable)       # units of the worker's time
                if units <= 1e-9:
                    continue
                self._hire(employer, worker, units, pay, stats, world.government,
                           self.payroll if period > 1 else None, effective=units * s, good=good)
                if matched is not None:
                    if worker.employer_id is None:
                        stats["new_hires"] += 1
                    elif worker.employer_id != employer.id and worker not in kept:
                        stats["job_moves"] += 1       # its own employer didn't need it today: it moves
                    if worker.employer_id is None or worker not in kept or worker.employer_id == employer.id:
                        worker.employer_id = employer.id
                    worker.idle_days = 0
                    kept.add(worker)
                remaining[worker] -= units
                want -= units * s
                budget -= units * pay
                if min_contract > 0:
                    self.contracts.append({
                        "employer_id": employer.id, "worker_id": worker.id, "units": units,
                        "wage": pay, "good": good, "end_tick": world.tick + min_contract,
                    })
            book[1], book[2] = want, budget

        if matched is None:
            for book in books:
                hire_from(book, book[4])
        else:
            # Job matching: every employer first uses its own workers; then, if it still needs labour, it
            # hires job seekers who found a job today, or workers with a job elsewhere that their own
            # employer didn't need today (they move: job-to-job), or the spare time of busy ones.
            for book in books:
                hire_from(book, [w for w in book[4] if w.employer_id == book[0].id])
            # Vacancies: what employers still want (and can pay for) once their own workers are used:
            # the jobs they would fill from outside (read by tomorrow's matching).
            self.last_vacancies = sum(max(0.0, min(b[1], b[2] / ref_wage if ref_wage > 0 else b[1])) for b in books)
            for book in books:
                hire_from(book, [w for w in book[4] if (w.employer_id is None and w in matched)
                                 or (w.employer_id is not None and w.employer_id != book[0].id)])

        if matched is not None:
            # A worker its employer hasn't needed for layoff_days days in a row is laid off and searches again.
            for w in offers:
                if w.employer_id is None:
                    continue
                if w in kept:
                    w.idle_days = 0
                    continue
                w.idle_days = getattr(w, "idle_days", 0) + 1
                if w.idle_days >= rules.layoff_days:
                    w.employer_id, w.idle_days = None, 0
                    stats["layoffs"] += 1
        # Government spending (wage subsidy, public works, then unemployment benefits; see government.py).
        gov = world.government
        if gov.enabled and gov.wage_subsidy > 0:
            self._wage_subsidy(world, stats)
        if gov.enabled and gov.labor_purchase > 0:
            gov.fund(world)                       # the funding strategy's own bond sales for today
            # What hiring labor_purchase units costs at the cheapest asking wages on offer.
            want, units = 0.0, gov.labor_purchase
            for w in offers:
                take = min(units, remaining[w])
                want += take * w.asking_wage
                units -= take
                if units <= 1e-9:
                    break
            stats["gov_hired"] += self._public_works(world, offers, remaining, gov.labor_purchase, stats,
                                                     budget=gov.affordable(world, want))
        elif gov.enabled:
            gov.fund(world)
        if gov.benefit_rate > 0:
            self._benefits(world, offers, remaining, stats)
        if gov.enabled and gov.income_floor_days > 0:
            self._income_floor(world, prices, stats)
        if gov.enabled and world.agents:
            # The player's spending policies (income support, give-aways, public services).
            gov.policies.run(world, offers, remaining, stats)
        if gov.enabled:
            self._spend_surplus(world, offers, remaining, stats)

        if rules.subsistence_enabled and rules.industries_enabled:
            stats["subsistence"] = self._subsistence(world, stats)

        # Unused capacity = withheld (not offered: the agent didn't need to work) + idle
        # (offered but nobody hired it).
        stats["unused"] = max(0.0, stats["capacity"] - stats["own_use"] - stats["hired"] - stats["gov_hired"]
                              - stats.get("subsistence", 0.0))     # (autonomous production uses labour too)
        stats["idle"] = max(0.0, stats["offered"] - stats["hired"] - stats["gov_hired"])
        stats["withheld"] = max(0.0, stats["unused"] - stats["idle"])
        stats["workers_hired"] = sum(1 for a in offers if a.labor_sold > 1e-9)
        stats.update(labour_breakdown(world))
        self.stats = stats

    def _spend_surplus(self, world, offers, remaining, stats):
        """The treasury's cash left after the day's spending goes where the player said
        (government.surplus_* shares of it, in order: repay debt, public works, transfers); the
        rest stays in the treasury. Only cash already there is used: nothing is borrowed or created."""
        gov = world.government
        # Only cash above a reserve (surplus_reserve_days of average committed spending: not what
        # this rule itself spent, or the reserve would feed on its own spending) counts as left over.
        reserve = gov.surplus_reserve_days * gov.structural_committed_daily()
        start = gov.treasury
        spare = lambda: max(0.0, gov.treasury - reserve)
        if spare() <= 1e-6:
            return
        # Each share is of what is left after the step before (a waterfall): 100% public works
        # then 100% transfers hires all the idle labour it can, and pays out whatever remains.
        repay = spare() * min(1.0, max(0.0, gov.surplus_repay_debt))
        if repay > 1e-6 and gov.debt.bonds:
            gov.debt.repay_early(world, repay)
        works = spare() * min(1.0, max(0.0, gov.surplus_public_works))
        if works > 1e-6:
            stats["gov_hired"] += self._public_works(world, offers, remaining, math.inf, stats, budget=works)
        gov.step_surplus += max(0.0, start - gov.treasury)       # (repayments and public works so far)
        start = gov.treasury
        transfers = spare() * min(1.0, max(0.0, gov.surplus_transfers))
        if transfers > 1e-6 and world.agents:
            each = transfers / len(world.agents)
            for a in world.agents:
                a.money += each
                economy.earn(a, each, "transfers")
            gov.treasury -= transfers
            gov.spent["transfers"] += transfers
            gov.step_spent["transfers"] += transfers
            gov.step_surplus += transfers

    @staticmethod
    def _public_works(world, offers, remaining, wanted, stats, budget=math.inf):
        """The government hires up to ``wanted`` units of the labour nobody else hired, at each
        worker's asking wage, spending at most ``budget`` (cash the treasury has: callers pass
        what is affordable). With public_works_output "services" their work relieves the needs of
        the people most in need (policies.deliver_public_services). Returns the units hired."""
        gov = world.government
        hired = 0.0
        matched, kept = getattr(world.labor, "_matched", None), getattr(world.labor, "_kept", set())
        for worker in offers:
            if wanted - hired <= 1e-9 or budget <= 1e-9:
                break
            if not can_hire_public(worker, matched, kept):
                continue
            units = min(remaining[worker], wanted - hired)
            if worker.asking_wage > 0:
                units = min(units, budget / worker.asking_wage)
            if units <= 1e-9:
                continue
            pay = units * worker.asking_wage
            gov.spend("public_works", pay)
            budget -= pay
            tax = gov.tax("wage", pay)
            gov.collect("wage", tax)
            worker.money += pay - tax
            economy.earn(worker, pay - tax, "government", gross=pay)
            worker.labor_sold += units
            worker.employers["Government"] = worker.employers.get("Government", 0) + units
            remaining[worker] -= units
            hired += units
            gov.labor_bought += units
            if matched is not None:
                if worker.employer_id is None:
                    worker.employer_id = GOV_EMPLOYER          # a job seeker takes a public job
                if worker.employer_id == GOV_EMPLOYER:
                    worker.idle_days = 0
                    kept.add(worker)
        if hired > 1e-9 and gov.public_works_output == "services":
            for need, relief in deliver_public_services(world, hired).items():
                gov.step_services[need] = gov.step_services.get(need, 0.0) + relief
        elif hired > 1e-9 and gov.public_works_output == "infrastructure":
            world.infrastructure += hired
        return hired

    @staticmethod
    def subsistence_options(rules):
        """[(good, units per unit of labour)] agents can make on their own: rules.subsistence_rates
        (water and food by default). A good that doesn't exist in this game is replaced by the best
        one that does for the same need, at a rate giving the same relief per unit of labour."""
        options = {}
        for g, rate in rules.subsistence_rates.items():
            if rate <= 0:
                continue
            need = CATALOG_NEED.get(g)
            if g in rules.active_goods and rules.need_of(g) in rules.consumer_needs:
                options[g] = max(options.get(g, 0.0), rate)
            elif need in rules.consumer_needs and rules.goods_for(need):
                best = rules.goods_for(need)[0]
                relief = rate * CATALOG_RELIEF.get((g, need), 0.0)
                if relief > 0:
                    options[best] = max(options.get(best, 0.0), relief / rules.relief(best, need))
        return list(options.items())

    def autonomy_vs_job(self, a, world, prices):
        """(relief per unit of labour making it itself, relief per unit of labour from the wage, good)
        for the agent's most urgent need that autonomous production can meet; None without one."""
        rules = world.rules
        options = LaborMarket.subsistence_options(rules)
        if not options:
            return None
        good, rate = max(options, key=lambda opt: (economy.urgency(a, rules.need_of(opt[0]), rules), opt[1]))
        need = rules.need_of(good)
        home = (rate * min(skill(a, good, rules), rules.subsistence_skill_cap) * autonomous_factor(a, rules, good)
                * rules.relief(good, need))
        net_wage = self.wage * (1 - world.government.tax_wage)
        # What a wage actually buys: the goods for this need someone has to spare, at the price this
        # agent would pay (with delivery beyond the trade radius). Nothing on sale: a wage can't
        # buy it today, so fetching it is worth more.
        per_dollar = 0.0
        for g in rules.goods_for(need):
            sellers = world.spare_table.get(g, {}) if world.spare_table else {}
            if prices.get(g, 0) <= 0 or not any(s is not a for s in sellers):
                continue
            factor = min(world.delivery_factor(a, s) for s in sellers if s is not a)
            per_dollar = max(per_dollar, rules.relief(g, need) / (prices[g] * factor))
        return home, net_wage * per_dollar, good

    @staticmethod
    def _subsistence(world, stats=None):
        """Autonomous production: every agent puts the labour it has left (after its own
        industries and any job) into making a little water or food on its own, at
        rules.subsistence_rates units per unit of labour (about enough to live on if it works at
        nothing else). Each day it makes the one its most urgent need calls for (less so when it
        holds some already). Fractions of a unit accumulate until a whole unit is made.
        Returns the labour used."""
        rules = world.rules
        options = LaborMarket.subsistence_options(rules)
        used, agents, units = 0.0, 0, 0.0
        for a in world.agents:
            a.subsistence_made = {}
            a.subsistence_labor = 0.0
            if not options:
                continue
            spare = a.capacity_now - getattr(a, "own_labor", 0.0) - a.labor_sold
            if rules.survival_effort > 0 and economy.alarmed(a, rules):
                # An agent short of food or water puts up to survival_effort of the labour it can give
                # today (after the same needs penalties as paid work) into fetching water or growing
                # food, even labour it had offered for hire and nobody took.
                spare = max(spare, a.capacity_now * rules.survival_effort
                            - getattr(a, "own_labor", 0.0) - a.labor_sold)
            if spare <= 1e-9:
                continue
            # Most urgent need first; for a need it already has stock of, less so.
            def score(opt):
                need = rules.need_of(opt[0])
                return (economy.urgency(a, need, rules) - economy.held_relief(a, need, rules), opt[1])
            good, rate = max(options, key=score)
            # Producing a good autonomously builds experience in it and raises output per labour;
            # experience in unrelated industries still reduces self-sufficiency (autonomous_factor).
            # Practice helps only up to rules.subsistence_skill_cap: it stays a meagre living.
            made = spare * rate * min(skill(a, good, rules), rules.subsistence_skill_cap) * autonomous_factor(a, rules, good)
            if rules.specialization_enabled:
                a.experience[good] = a.experience.get(good, 0.0) + spare
            done = a.subsistence.get(good, 0.0) + made
            whole = int(done + 1e-9)
            if whole:
                a.inventory.add(good, whole)
                a.flow["produced"][good] = a.flow["produced"].get(good, 0) + whole
            a.subsistence[good] = done - whole
            a.subsistence_made[good] = made
            a.subsistence_labor = spare
            used += spare
            agents += 1
            units += made
        if stats is not None:
            stats["subsistence_agents"] = agents
            stats["subsistence_units"] = units
        return used

    def _benefits(self, world, offers, remaining, stats):
        """Unemployment benefit: benefit_rate x the wage for every unit of labour offered and not
        hired, paid from the treasury (pro rata when it can't pay it all)."""
        gov = world.government
        wage = self.wage
        owed = {w: remaining[w] * wage * gov.benefit_rate for w in offers if remaining[w] > 1e-9}
        total = sum(owed.values())
        if total <= 0:
            return
        can = gov.affordable(world, total)        # cash, or bonds by the funding strategy
        if can <= 0:
            return
        scale = min(1.0, can / total)
        for worker, amount in owed.items():
            pay = amount * scale
            gov.spend("benefits", pay)
            worker.money += pay
            economy.earn(worker, pay, "benefits")
        stats["benefits"] = total * scale

    def match_workers(self, world, offers, stats):
        """Job search and matching (rules.job_matching_enabled; see rules.py). Separations first: a
        share of jobs ends each month (and a job whose employer is gone ends). Then tightness =
        vacancies (labour employers wanted and could pay for beyond their own workers, yesterday)
        / labour job seekers offer, and each job seeker finds a job today with the daily chance that
        makes job_finding_month x sqrt(tightness) a month (at most job_finding_max_month). Public jobs
        (public works, public services) are jobs like any other: held by GOV_EMPLOYER. Returns the job
        seekers who found one (they may be hired today, by a firm or the government)."""
        rules = world.rules
        rng = world.streams["jobs"]
        month = max(1, rules.month_steps)
        quit_day = 1 - (1 - rules.job_separation_month) ** (1 / month)
        attached = 0.0
        for w in offers:
            if w.employer_id is None:
                continue
            boss = world.agent_by_id(w.employer_id) if w.employer_id != GOV_EMPLOYER else world.government
            gone = boss is None or (boss is not world.government and boss not in world.alive)
            if gone or rng.random() < quit_day:
                w.employer_id = None
                stats["separations"] += 1
            else:
                attached += w.offered
        seekers = [w for w in offers if w.employer_id is None]
        seeking = sum(w.offered for w in seekers)
        # Vacancies: labour employers wanted beyond their own workers yesterday (see clear).
        vacancies = max(0.0, getattr(self, "last_vacancies", stats["wanted"] - attached))
        tightness = vacancies / seeking if seeking > 1e-9 else (10.0 if vacancies > 0 else 0.0)
        monthly = min(rules.job_finding_max_month, rules.job_finding_month * math.sqrt(tightness))
        daily = 1 - (1 - monthly) ** (1 / month)
        if not getattr(self, "jobs_started", False):
            # Day 1: the economy starts with people in jobs (no one has had to search yet).
            found, self.jobs_started = set(seekers), True
        else:
            found = {w for w in seekers if rng.random() < daily}
        stats.update(vacancies=vacancies, seeking=seeking, job_seekers=len(seekers), tightness=tightness,
                     job_finding_month=monthly, found_job=len(found))
        return found

    @staticmethod
    def _wage_subsidy(world, stats):
        """The treasury pays employers government.wage_subsidy of the wages for today's work (cash,
        or bonds by the funding strategy; pro rata when it can't pay it all)."""
        gov = world.government
        owed = {a: a.flow.get("wages_worked", 0.0) * gov.wage_subsidy for a in world.agents
                if a.flow.get("wages_worked", 0.0) > 0}
        total = sum(owed.values())
        can = gov.affordable(world, total) if total > 0 else 0.0
        if can <= 0:
            return
        scale = min(1.0, can / total)
        for employer, amount in owed.items():
            pay = amount * scale
            gov.spend("subsidies", pay)
            employer.money += pay
            economy.earn(employer, pay, "transfers")
        stats["wage_subsidy"] = total * scale

    @staticmethod
    def _income_floor(world, prices, stats):
        """Minimum income guarantee: anyone whose money would last fewer than
        government.income_floor_days of their living costs is topped up to it (cash, or bonds by the
        funding strategy; pro rata when the treasury can't pay it all)."""
        gov, rules = world.government, world.rules
        owed = {}
        for a in world.agents:
            gap = gov.income_floor_days * economy.living_cost(a, prices, rules) - economy.money_of(a)
            if gap > 1e-9:
                owed[a] = gap
        total = sum(owed.values())
        can = gov.affordable(world, total) if total > 0 else 0.0
        if can <= 0:
            return
        scale = min(1.0, can / total)
        for agent, amount in owed.items():
            pay = amount * scale
            gov.spend("transfers", pay)
            agent.money += pay
            economy.earn(agent, pay, "transfers")
        stats["income_floor"] = total * scale
        stats["income_floor_people"] = len(owed)

    @staticmethod
    def _hire(employer, worker, units, wage, stats, gov=None, payroll=None, effective=None, good=None):
        pay = units * wage
        employer.flow["wages_paid"] = employer.flow.get("wages_paid", 0.0) + pay   # a cost when worked
        employer.flow["wages_worked"] = employer.flow.get("wages_worked", 0.0) + pay  # (wage subsidy base)
        if payroll is not None:
            # Weekly or monthly pay: earned today, paid (and taxed) on payday.
            key = (employer.id, worker.id)
            payroll[key] = payroll.get(key, 0.0) + pay
        else:
            employer.money -= pay
            tax = gov.tax("wage", pay) if gov else 0.0     # salary tax, withheld from the pay
            if tax:
                gov.collect("wage", tax)
            worker.money += pay - tax
            economy.earn(worker, pay - tax, "wages", gross=pay)
        worker.labor_sold += units
        worker.employers[employer.name] = worker.employers.get(employer.name, 0) + units
        if good is not None:
            worker.experience[good] = worker.experience.get(good, 0.0) + units   # learning on the job
        done = units if effective is None else effective      # work done: time x skill
        employer.labor_available += done
        employer.labor_bought += done
        employer.flow["labor_used"] += done
        stats["hired"] += units
        stats["hires"] += 1

    def to_dict(self):
        return {"wage": self.wage, "multiplier": self.multiplier, **self.stats,
                "active_contracts": len(self.contracts), "severance_total": round(self.severance_total, 2),
                "wages_owed": round(sum(self.payroll.values()), 2), "paid_last": round(self.paid_last, 2),
                "unpaid_last": round(self.unpaid_last, 2)}
