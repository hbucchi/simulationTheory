"""The central government and its central bank.

Fiscal policy (the government):
- Taxes, collected into the treasury:
    production tax: a share of the money of every sale of goods (paid by the seller);
    salary tax: a share of every wage (withheld from the worker's pay);
    profit tax: a share of every company's and bank's profit (goods sold - wages, or interest).
- Spending, every step, from the treasury:
    1. public works: ``labor_purchase`` units of labour hired at each worker's asking wage; what
       the treasury can't pay is paid with newly created money (how money is injected);
    2. unemployment benefit: ``benefit_rate`` x the market wage for every unit of labour an agent
       offered and nobody hired (pro rata if the treasury runs short);
    3. the player's public spending policies, in order (policies.py: income support, resources
       given away, public services; by default a food and water safety net);
    4. what is left in the treasury is the player's call (``surplus_*`` shares, applied in order):
       repay debt early, hire idle labour for public works, pay out equally to every agent. Whatever
       they don't allocate stays in the treasury. Nothing is spent this way by default.

- ``min_wage``: the lowest wage per unit of labour (a day's work) anyone may be paid; workers
  never ask for less and employers pay at least this. 0 = no minimum wage.

Monetary policy (the central bank):
- ``min_rate``: no asset may be valued at a return below this rate. The effective return of an
  asset is max(its own asset_return, min_rate), so raising the rate lowers every asset's price
  (price = output x good price / return). Bank deposit rates never go below it.
- ``capital_ratio`` (Basel): a commercial bank's equity must be at least this share of its
  risk-weighted assets: its loans (cash reserves carry no risk, weight 0). At 12%, every $1 of
  equity backs at most $8.33 of loans. Equity is the owners' own money; deposits are third
  parties' money, so this caps how far a bank may lend other people's money against its own.
- ``reserve_requirement``: commercial banks must hold this share of their deposits in an
  account at the central bank (see banking.py). The central bank pays ``reserve_rate`` on it.
- ``lender_of_last_resort``: when on, the central bank lends to a solvent bank that runs out
  of cash (to pay depositors or meet the requirement), at the policy rate + ``llr_penalty``.
  That money is newly created and disappears again when the bank repays.

The policy starts from the game rules and can be changed while the game runs. With the
government switched off (``enabled`` False) none of this applies: no taxes, no spending, no
policy rate, no capital or reserve rules and no lender of last resort.
"""

POLICY = ("min_wage", "min_rate", "labor_purchase", "capital_ratio", "tax_production", "tax_wage", "tax_profit",
          "benefit_rate", "savings_to_bonds", "bond_issue_mode", "bond_issue_month", "money_financing", "surplus_repay_debt", "surplus_public_works", "surplus_transfers", "public_works_output", "wage_subsidy", "investment_credit", "income_floor_days", "surplus_reserve_days", "reserve_requirement", "reserve_rate", "lender_of_last_resort",
          "llr_penalty", "bonds_enabled", "debt_limit", "bond_spread", "bond_days", "pay_period",
          "min_contract_days", "severance_rate",
          "taylor_enabled", "inflation_target", "neutral_rate", "taylor_unemployment", "bond_risk_max",
          "taylor_inflation_measure", "taylor_unemployment_measure")
TAXES = ("production", "wage", "profit")

from .bonds import PublicDebt  # noqa: E402
from .policies import AUDIENCES, DISTRIBUTIONS, KINDS, Policies  # noqa: E402

SPENDING = ("public_works", "benefits", "subsidies", "reserve_interest", "transfers", "interest", "debt_repaid")

POLICY_OPTIONS = {"kinds": KINDS, "audiences": AUDIENCES, "distributions": DISTRIBUTIONS}

# Approval: weights of its parts (they add up to 1), then the lives factor (see update_approval).
# The cash reserve is sized on a year's average of committed spending (see structural_committed_daily).
RESERVE_BASE_DAYS = 360
APPROVAL_WEIGHTS = {"wellbeing": 0.35, "employment": 0.20, "safety": 0.15, "inflation": 0.15, "taxes": 0.15}
# Deaths per 1,000 people in the last 30 days that halve the lives score (and so take a quarter off approval).
APPROVAL_DEATHS_HALF = 2.0


def inflation_score(inflation, target, half=0.10):
    """How happy agents are with inflation (1 = on target), on a log scale: the excess is
    d = |ln((1 + inflation) / (1 + target))| and the score 1 / (1 + d / ln(1 + half)). With half
    = 10%: 12% inflation (target 2%) scores 0.5, 39% scores 0.24, 316% 0.06, 1,000% 0.04."""
    import math
    d = abs(math.log(max(1e-9, 1 + inflation)) - math.log(max(1e-9, 1 + target)))
    return 1.0 / (1.0 + d / math.log(1 + half))


def _policy(name):
    """A policy setting that reads as 0 / False while the government is switched off."""
    return property(lambda self: self._policy[name] if self.enabled else type(self._policy[name])(),
                    lambda self, v: self._policy.__setitem__(name, v))


class Government:
    def __init__(self, min_rate=0.0, labor_purchase=0.0, capital_ratio=0.12, enabled=True, policies=None, **policy):
        self.enabled = enabled
        self._policy = {"min_rate": min_rate, "labor_purchase": labor_purchase, "capital_ratio": capital_ratio,
                        "min_wage": 0.0, "tax_production": 0.0, "tax_wage": 0.0, "tax_profit": 0.0, "benefit_rate": 0.0,
                        "surplus_repay_debt": 0.0, "surplus_public_works": 0.0, "surplus_transfers": 0.0,
                        "public_works_output": "nothing", "wage_subsidy": 0.0, "investment_credit": 0.0,
                        "income_floor_days": 0.0, "surplus_reserve_days": 0.0,
                        "savings_to_bonds": False, "bond_issue_mode": "cover_spending", "bond_issue_month": 0.0,
                        "money_financing": False,
                        "reserve_requirement": 0.0, "reserve_rate": 0.0,
                        "lender_of_last_resort": False, "llr_penalty": 0.0,
                        "bonds_enabled": False, "debt_limit": 0.0, "bond_spread": 0.0, "bond_days": 360,
                        "pay_period": "daily", "min_contract_days": 0, "severance_rate": 0.0,
                        "taylor_enabled": False, "inflation_target": 0.02,
                        "neutral_rate": 0.02, "taylor_unemployment": 0.05, "bond_risk_max": 0.0,
                        "taylor_inflation_measure": "core", "taylor_unemployment_measure": "people"}
        self._policy.update(policy)
        self.money_created = 0.0   # total new money paid out so far (central bank: money financing, reserve interest)
        self.unfunded = {}         # spending that found no cash (should stay 0: callers check affordable())
        self.labor_bought = 0.0    # total labour bought so far
        self.last_spent = 0.0      # money created in the latest step
        self.treasury = 0.0        # taxes collected and not yet spent
        self.revenue = {t: 0.0 for t in TAXES}           # taxes collected so far, by tax
        self.step_revenue = {t: 0.0 for t in TAXES}      # ... in the latest step
        self.spent = {k: 0.0 for k in SPENDING}
        self.step_spent = {k: 0.0 for k in SPENDING}
        self.debt = PublicDebt()   # government bonds (bonds.py)
        self.llr_outstanding = 0.0   # central bank loans to banks not yet repaid (newly created money)
        self.llr_lent = 0.0          # all it has lent so far
        self.cb_income = 0.0         # interest banks paid on those loans (goes to the treasury)
        self.revenue_days = []      # taxes collected on each of the last 30 days
        self.rev_by_day = []        # {production, wage, profit} per day (last 30 days)
        self.spend_by_day = []      # {public_works, benefits, ...} per day (last 30 days)
        self.committed_by_day = []  # committed spending per day (last year; see committed_daily)
        self.step_surplus = 0.0     # spent today by the leftover-cash rule
        self.services_by_day = []   # {need: relief} public works delivered each of the last 30 days
        self.step_services = {}     # ... today
        self.planning_rate = None   # policy rate firms price on (follows min_rate slowly; daily)
        self.approval = 0.5         # 0..1 government approval rating (foundation for elections)
        self.approval_breakdown = {"wellbeing": 0.5, "employment": 0.5, "safety": 0.5, "inflation": 0.5, "taxes": 0.5,
                                   "lives": 1.0, "deaths_month": 0}
        self.taylor_last = None     # the latest Taylor-rule decision and its inputs
        self.policies = Policies(policies or ())   # public spending the player designed (policies.py)

    def receive(self, amount):
        """Central bank income (interest on its loans): into the treasury."""
        if amount > 0:
            self.treasury += amount
            self.cb_income += amount

    @classmethod
    def from_rules(cls, rules):
        return cls(rules.gov_min_rate, rules.gov_labor_purchase, rules.capital_ratio, rules.government_enabled,
                   policies=rules.gov_policies,
                   min_wage=rules.gov_min_wage, tax_production=rules.tax_production, tax_wage=rules.tax_wage, tax_profit=rules.tax_profit,
                   benefit_rate=rules.benefit_rate, surplus_repay_debt=rules.surplus_repay_debt,
                   savings_to_bonds=rules.savings_to_bonds, bond_issue_mode=rules.bond_issue_mode,
                   bond_issue_month=rules.bond_issue_month, money_financing=rules.money_financing,
                   surplus_public_works=rules.surplus_public_works, surplus_transfers=rules.surplus_transfers,
                   public_works_output=rules.public_works_output, wage_subsidy=rules.gov_wage_subsidy,
                   investment_credit=rules.gov_investment_credit, income_floor_days=rules.gov_income_floor_days,
                   surplus_reserve_days=rules.surplus_reserve_days,
                   reserve_requirement=rules.reserve_ratio, reserve_rate=rules.reserve_rate,
                   lender_of_last_resort=rules.lender_of_last_resort, llr_penalty=rules.llr_penalty,
                   bonds_enabled=rules.gov_bonds_enabled, debt_limit=rules.gov_debt_limit,
                   bond_spread=rules.gov_bond_spread, bond_days=rules.gov_bond_days, pay_period=rules.pay_period,
                   min_contract_days=rules.min_contract_days, severance_rate=rules.severance_rate,
                   taylor_enabled=rules.taylor_enabled, inflation_target=rules.inflation_target,
                   neutral_rate=rules.neutral_rate, taylor_unemployment=rules.taylor_unemployment,
                   taylor_inflation_measure=rules.taylor_inflation_measure,
                   taylor_unemployment_measure=rules.taylor_unemployment_measure,
                   bond_risk_max=rules.gov_bond_risk_max)

    # The policy in force: nothing while the government is switched off.
    min_wage = _policy("min_wage")
    min_rate = _policy("min_rate")
    labor_purchase = _policy("labor_purchase")
    capital_ratio = _policy("capital_ratio")
    tax_production = _policy("tax_production")
    tax_wage = _policy("tax_wage")
    tax_profit = _policy("tax_profit")
    benefit_rate = _policy("benefit_rate")
    surplus_repay_debt = _policy("surplus_repay_debt")
    savings_to_bonds = _policy("savings_to_bonds")
    bond_issue_mode = _policy("bond_issue_mode")
    bond_issue_month = _policy("bond_issue_month")
    money_financing = _policy("money_financing")
    surplus_public_works = _policy("surplus_public_works")
    surplus_transfers = _policy("surplus_transfers")
    public_works_output = _policy("public_works_output")
    wage_subsidy = _policy("wage_subsidy")
    investment_credit = _policy("investment_credit")
    income_floor_days = _policy("income_floor_days")
    surplus_reserve_days = _policy("surplus_reserve_days")
    reserve_requirement = _policy("reserve_requirement")
    reserve_rate = _policy("reserve_rate")
    lender_of_last_resort = _policy("lender_of_last_resort")
    llr_penalty = _policy("llr_penalty")
    bonds_enabled = _policy("bonds_enabled")
    debt_limit = _policy("debt_limit")
    bond_spread = _policy("bond_spread")
    bond_days = _policy("bond_days")
    pay_period = _policy("pay_period")
    min_contract_days = _policy("min_contract_days")
    severance_rate = _policy("severance_rate")
    taylor_enabled = _policy("taylor_enabled")
    inflation_target = _policy("inflation_target")
    neutral_rate = _policy("neutral_rate")
    taylor_unemployment = _policy("taylor_unemployment")
    taylor_inflation_measure = _policy("taylor_inflation_measure")
    taylor_unemployment_measure = _policy("taylor_unemployment_measure")
    bond_risk_max = _policy("bond_risk_max")

    def set(self, name, value):
        if name not in POLICY:
            raise KeyError(name)
        self._policy[name] = value

    def effective_return(self, rules, good, planned=False):
        """Daily return investors require from ``good``'s business: the policy rate + the equity
        premium (rules.required_return_premium, a year), or the asset's own asset_return if higher.
        With the government off: the premium (or asset_return). ``planned``: the return firms build
        into their prices, on the policy rate they plan on (see update_planning_rate)."""
        premium = rules.required_return_premium
        daily = (1 + premium) ** (1 / (12 * rules.month_steps)) - 1 if premium > 0 else 0.0
        rate = self.planning_rate if planned and self.planning_rate is not None else self.min_rate
        return max(rules.asset_return[good], rate + daily if self.enabled else daily)

    def update_planning_rate(self, rules):
        """Once a day: the policy rate firms plan their prices on closes 1 - 0.5^(1 / half-life) of
        its gap to the actual rate (rules.cost_of_capital_half_life_days; 0 = at once). It starts at
        the actual rate."""
        half_life = rules.cost_of_capital_half_life_days
        if self.planning_rate is None or half_life <= 0:
            self.planning_rate = self.min_rate
        else:
            self.planning_rate += (1 - 0.5 ** (1 / half_life)) * (self.min_rate - self.planning_rate)

    # ---------- taxes ----------

    def begin_step(self):
        # Taxes & spending of each of the last 30 days (for monthly budget breakdown).
        self.revenue_days.append(sum(self.step_revenue.values()))
        del self.revenue_days[:-30]
        self.rev_by_day.append(dict(self.step_revenue))
        del self.rev_by_day[:-30]
        self.spend_by_day.append(dict(self.step_spent))
        del self.spend_by_day[:-30]
        # Committed spending of the day: everything but debt repaid and what the leftover-cash rule spent.
        self.committed_by_day.append(max(0.0, sum(v for k, v in self.step_spent.items() if k != "debt_repaid")
                                         - self.step_surplus))
        del self.committed_by_day[:-RESERVE_BASE_DAYS]
        self.services_by_day.append(self.step_services)
        del self.services_by_day[:-30]
        self.step_services = {}
        self.step_revenue = {t: 0.0 for t in TAXES}
        self.step_spent = {k: 0.0 for k in SPENDING}
        self.step_surplus = 0.0
        self.last_spent = 0.0

    def committed_daily(self, days=30):
        """Average daily committed spending over the last ``days`` days (interest, benefits, planned
        public works, spending policies; not debt repayments or what the leftover-cash rule spent)."""
        recent = self.committed_by_day[-days:]
        return sum(recent) / len(recent) if recent else 0.0

    def structural_committed_daily(self):
        """Committed spending a day averaged over the last year (RESERVE_BASE_DAYS): what the cash reserve
        is sized on. A buffer is there to be drawn in a slump: sized on the last month, it grew with the
        unemployment benefit just when unemployment rose, so leftover cash and the public works it pays
        stopped exactly then, and unemployment swung between 5% and 45% (a pro-cyclical rule)."""
        return self.committed_daily(RESERVE_BASE_DAYS)

    def update_approval(self, world):
        """Government approval (0..1), moving 10% a day toward its target: APPROVAL_WEIGHTS of
        - wellbeing (the average agent's),
        - employment (1 - the share of the labour force out of work, ILO),
        - safety (1 - the share of people lacking a survival or security need: thirst, hunger,
          health, shelter, sleep),
        - price stability (inflation on a log scale, see inflation_score),
        - taxes (1 - the three tax rates together / 120%),
        times the lives factor 0.5 + 0.5 / (1 + d / APPROVAL_DEATHS_HALF), d = deaths per 1,000 people
        in the last 30 days: deaths from want can cost up to half of a government's approval."""
        if not world.agents:
            return
        wb = sum(a.wellbeing for a in world.agents) / len(world.agents)
        hist = world.recorder.history
        last = hist[-1] if hist else {}
        emp = max(0.0, min(1.0, 1.0 - last.get("lf_unemployment", 0.0)))
        safety = max(0.0, min(1.0, 1.0 - last.get("in_need_core", 0.0)))
        inf = last.get("inflation_policy")
        inf = last.get("inflation", 0.0) if inf is None else inf
        inf_score = inflation_score(inf, self.inflation_target, world.rules.approval_inflation_half)
        tax_sum = self.tax_production + self.tax_wage + self.tax_profit
        tax_score = max(0.0, min(1.0, 1.0 - tax_sum / 1.2))
        month = list(hist)[-world.rules.month_steps:]
        population = sum(s.get("population", 0) for s in month) / len(month) if month else len(world.agents)
        deaths = sum(s.get("deaths", 0) for s in month)
        per_1000 = deaths / population * 1000 if population else 0.0
        lives = 0.5 + 0.5 / (1 + per_1000 / APPROVAL_DEATHS_HALF)
        scores = {"wellbeing": wb, "employment": emp, "safety": safety, "inflation": inf_score, "taxes": tax_score}
        target = max(0.0, min(1.0, sum(APPROVAL_WEIGHTS[k] * v for k, v in scores.items()) * lives))
        self.approval_breakdown = {**{k: round(v, 3) for k, v in scores.items()},
                                   "lives": round(lives, 3), "deaths_month": deaths}
        if world.tick <= 1:
            self.approval = target
        else:
            self.approval += 0.10 * (target - self.approval)

    def budget_month(self, world):
        """30-day projected monthly inflows (by tax) and outflows (by spending category)."""
        month = world.rules.month_steps if world is not None else 30
        rev_rows = self.rev_by_day + ([self.step_revenue] if any(self.step_revenue.values()) else [])
        rev_rows = rev_rows[-month:]
        days_r = max(1, len(rev_rows))
        scale_r = month / days_r
        inflows = {t: round(sum(r.get(t, 0.0) for r in rev_rows) * scale_r, 2) for t in TAXES}
        inflows["total"] = round(sum(inflows.values()), 2)

        sp_rows = self.spend_by_day + ([self.step_spent] if any(self.step_spent.values()) else [])
        sp_rows = sp_rows[-month:]
        days_s = max(1, len(sp_rows))
        scale_s = month / days_s
        outflows = {k: round(sum(r.get(k, 0.0) for r in sp_rows) * scale_s, 2)
                    for k in ("public_works", "benefits", "subsidies", "interest", "transfers", "reserve_interest", "debt_repaid")}
        pol_days = max((len(p.daily) for p in self.policies.items), default=0)
        pol_sum = sum(sum(p.daily) for p in self.policies.items)
        outflows["policies"] = round(pol_sum * (month / pol_days), 2) if pol_days > 0 else 0.0
        # (Policy spending is already inside transfers and public works: "policies" shows how much
        # of them it was, and isn't added again.)
        outflows["total"] = round(sum(v for k, v in outflows.items() if k not in ("debt_repaid", "policies")), 2)
        return {
            "days": days_r,
            "month_steps": month,
            "inflows": inflows,
            "outflows": outflows,
            "net": round(inflows["total"] - outflows["total"], 2),
        }

    def tax(self, kind, base):
        """The tax due on ``base`` money of ``kind`` ("production", "wage" or "profit")."""
        rate = getattr(self, f"tax_{kind}")
        return base * rate if base > 0 and rate > 0 else 0.0

    def collect(self, kind, amount):
        if amount > 0:
            self.treasury += amount
            self.revenue[kind] += amount
            self.step_revenue[kind] += amount

    def affordable(self, world, amount):
        """How much of ``amount`` the government can pay now: it first raises cash by its funding
        strategy (bonds, if allowed), then pays from the treasury. With money financing on, the
        central bank covers the rest with new money."""
        if amount <= 0:
            return 0.0
        self.borrow_for(world, amount)
        if self.money_financing:
            return amount
        return min(amount, max(0.0, self.treasury))

    def fund(self, world):
        """Once a day: the funding strategy's own bond sales (cash kept for later)."""
        if not (self.enabled and self.bonds_enabled):
            return
        need = self.debt.financing_need(world)
        if need > 1e-6:
            self.debt.borrow(world, need)

    def spend(self, kind, amount, created_ok=False):
        """Pay ``amount`` for ``kind`` from the treasury. Callers check affordable() first: what
        the treasury can't pay is new money only with money financing on (or for the central
        bank's own payments, ``created_ok``); otherwise it is recorded as unfunded. Returns the
        newly created part."""
        from_treasury = min(self.treasury, amount)
        self.treasury -= from_treasury
        created = amount - from_treasury
        if created < 1e-9:              # (float noise, not new money)
            self.treasury = max(0.0, self.treasury - created)
            created = 0.0
        if created > 0 and not (created_ok or self.money_financing):
            # Shouldn't happen (callers check affordable()): recorded so it shows, and still counted
            # as new money so the books balance.
            self.unfunded[kind] = self.unfunded.get(kind, 0.0) + created
        self.money_created += created
        self.last_spent += created
        self.spent[kind] += amount
        self.step_spent[kind] += amount
        return created

    def taylor_rate(self, world):
        """The yearly rate the Taylor rule asks for now, and its inputs: (rate, inflation,
        unemployment, output gap); None before a quarter of national accounts exists. Inflation is
        core (trimmed mean) or headline (taylor_inflation_measure); unemployment the month's average
        of people (ILO) or of labour units (taylor_unemployment_measure)."""
        hist = world.recorder.history
        if not hist or hist[-1].get("accounts_steps", 0) < 3 * world.rules.month_steps:
            return None
        key = "inflation_core" if self.taylor_inflation_measure == "core" else "inflation_policy"
        inflation = hist[-1].get(key)
        if inflation is None:                       # no reliable reading yet (price discovery)
            return None
        recent = list(hist)[-world.rules.month_steps:]
        jobs = "lf_unemployment" if self.taylor_unemployment_measure == "people" else "unemployment"
        unemployment = sum(s.get(jobs, 0.0) for s in recent) / len(recent)
        gap = -2.0 * (unemployment - self.taylor_unemployment)              # Okun's law
        rate = self.neutral_rate + inflation + 0.5 * (inflation - self.inflation_target) + 0.5 * gap
        return max(0.0, min(world.rules.taylor_max_rate, rate)), inflation, unemployment, gap

    def monthly(self, world):
        """Once a month: the central bank resets its rate by the Taylor rule (when on)."""
        if not (self.enabled and self.taylor_enabled):
            return
        found = self.taylor_rate(world)
        if found is None:
            return
        target, inflation, unemployment, gap = found
        before = (1 + self.min_rate) ** world.year_steps() - 1
        # Gradual: keep taylor_smoothing of last month's rate, move the rest toward the rule's rate.
        rho = world.rules.taylor_smoothing
        rate = rho * before + (1 - rho) * target
        self.set("min_rate", (1 + rate) ** (1 / world.year_steps()) - 1)
        seen = world.expected_inflation if world.rules.expectations_enabled else inflation
        self.taylor_last = {"rate": rate, "target_rate": target, "inflation": inflation,
                            "unemployment": unemployment, "gap": gap,
                            # The calculation, for the player: rule = neutral + inflation +
                            # 0.5 x (inflation - target) + 0.5 x gap, within 0-max; then smoothed.
                            "neutral": self.neutral_rate, "target": self.inflation_target,
                            "normal_unemployment": self.taylor_unemployment,
                            "rule_raw": self.neutral_rate + inflation + 0.5 * (inflation - self.inflation_target) + 0.5 * gap,
                            "max_rate": world.rules.taylor_max_rate, "smoothing": rho, "previous": before,
                            "inflation_measure": self.taylor_inflation_measure,
                            "unemployment_measure": self.taylor_unemployment_measure,
                            # The real rate: what borrowing costs after (expected) inflation.
                            "real_rate": (1 + rate) / (1 + seen) - 1 if seen > -1 else None}
        if abs(rate - before) >= 0.0025:
            world.log(f"Central bank {'raised' if rate > before else 'cut'} its rate to {rate:.2%} a year "
                      f"(inflation {inflation:.1%}, unemployment {unemployment:.0%})")

    def borrow_for(self, world, amount):
        """Make sure the treasury holds ``amount`` for a planned expense: sell bonds for what is
        missing (if bonds are allowed; every issue mode covers planned spending)."""
        short = amount - self.treasury
        if short > 1e-6 and self.bonds_enabled:
            self.debt.borrow(world, short)

    def to_dict(self, world=None):
        return {"enabled": self.enabled, **self._policy,
                "money_created": self.money_created, "labor_bought": self.labor_bought,
                "last_spent": self.last_spent, "treasury": round(self.treasury, 2),
                "approval": round(self.approval, 4),
                "approval_breakdown": dict(self.approval_breakdown),
                "approval_weights": APPROVAL_WEIGHTS,
                "budget_month": self.budget_month(world),
                "revenue": {k: round(v, 2) for k, v in self.revenue.items()},
                "step_revenue": {k: round(v, 2) for k, v in self.step_revenue.items()},
                "spent": {k: round(v, 2) for k, v in self.spent.items()},
                "unfunded": {k: round(v, 2) for k, v in self.unfunded.items()},
                "llr_outstanding": round(self.llr_outstanding, 2), "llr_lent": round(self.llr_lent, 2),
                "cb_income": round(self.cb_income, 2),
                "policies": self.policies.to_dict(),
                # Relief public works delivered over the last 30 days, by need (public_works_output).
                "public_services_month": {n: round(sum(d.get(n, 0.0) for d in self.services_by_day), 3)
                                          for n in sorted({n for d in self.services_by_day for n in d})},
                "taylor": self.taylor_last,
                "debt": self.debt.to_dict(world) if world is not None else None,
                "policy_options": POLICY_OPTIONS,
                "revenue_month": round(sum(self.revenue_days) * 30 / max(1, len(self.revenue_days)), 2),
                "step_spent": {k: round(v, 2) for k, v in self.step_spent.items()}}
