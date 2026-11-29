import math

from .. import economy
from .base import Module
from .invest import asset_yield, budget_needed, cash_needed, purchase_limit

# Smallest project worth starting (asset shares).
MIN_PROJECT_SHARES = 0.05
# Largest project an agent takes on at once (asset shares).
MAX_PROJECT_SHARES = 1.0
# The most adventurous agents (risk appetite 1) build up to 1 + ENTREPRENEUR_SCALE times as much,
# and agents with at least BORROW_APPETITE borrow for what their own money doesn't cover.
ENTREPRENEUR_SCALE = 4.0
BORROW_APPETITE = 0.3


def claimed_capital_goods(world):
    """{capital good: units projects still need to buy}, worked out once per step."""
    cache = world._step_cache
    if cache and "claimed" in cache:
        return cache["claimed"]
    claimed = {}
    for o in world.agents:
        if o.project:
            for k, units in o.project["need"].items():
                claimed[k] = claimed.get(k, 0) + max(0, units - o.inventory.count(k))
    if cache is not None:
        cache["claimed"] = claimed
    return claimed


# An industry with no or very little plant can still grow as if it had this many shares (entry).
ENTRY_SHARES = 1.0


def build_room(world, good, q):
    """Shares of ``good``'s industry that projects may still start now (rules.investment_adjustment):
    the industry's shares x (depreciation + max(0, q - 1) / adjustment), a year (at most
    investment_max_year), accrued daily up to a month's worth in world.build_room. inf when off."""
    r = world.rules
    if r.investment_adjustment <= 0:
        return math.inf
    cache = world._step_cache
    totals = cache.get("industry_shares") if cache else None
    if totals is None:
        totals = {}
        for a in world.agents:
            for g, s in a.assets.items():
                totals[g] = totals.get(g, 0.0) + s
        if cache is not None:
            cache["industry_shares"] = totals
    year = world.year_steps()
    rate = min(r.investment_max_year, r.depreciation.get(good, 0.0) + max(0.0, q - 1) / r.investment_adjustment)
    daily = max(totals.get(good, 0.0), ENTRY_SHARES) * rate / year
    room, last = world.build_room.get(good, (daily * r.month_steps, world.tick))   # (starts with a month's)
    room = min(daily * r.month_steps, room + daily * max(0, world.tick - last))
    world.build_room[good] = (room, world.tick)
    return room


def use_build_room(world, good, shares):
    room, tick = world.build_room.get(good, (0.0, world.tick))
    world.build_room[good] = (max(0.0, room - shares), tick)


def credit_rate(world):
    """Share of what new plant costs the treasury refunds (government.investment_credit; 0 when off)."""
    gov = world.government
    return gov.investment_credit if gov.enabled else 0.0


def ranked_builds(world, prices, asset_prices):
    """[(good, q, cost of one share)] for goods worth building (q >= build_min_q), best q first.
    q is the value of a share over what it costs after the investment tax credit. Worked out once per
    step (fresh outside a step)."""
    cache = world._step_cache
    if cache and "builds" in cache:
        return cache["builds"]
    out = []
    net = 1 - credit_rate(world)
    for good in world.rules.active_goods:
        cost = world.build_cost_money(good, prices)
        if not cost or cost <= 0:
            continue
        q = asset_prices[good] / (cost * net)
        if q >= world.rules.build_min_q and q > 0:
            out.append((good, q, cost))
    out.sort(key=lambda t: t[1], reverse=True)
    if cache is not None:
        cache["builds"] = out
    return out


def refund_credit(world, agent, cost, company=False):
    """Investment tax credit: the treasury refunds credit_rate of a new project's cost (cash, or
    bonds by the funding strategy; what it can't pay is lost). Into company cash for retained
    earnings. Returns the refund."""
    rate = credit_rate(world)
    if rate <= 0 or cost <= 0:
        return 0.0
    gov = world.government
    refund = gov.affordable(world, rate * cost)
    if refund <= 0:
        return 0.0
    gov.spend("subsidies", refund)
    if company:
        agent.company_cash += refund
    else:
        agent.money += refund
    economy.earn(agent, refund, "transfers")
    if agent.project is not None:
        agent.project["credit"] = round(refund, 2)
    return refund


class Build(Module):
    """Builds new asset shares (industry capacity) out of capital goods.

    No project yet: with money to spare (the same cash rules as Invest), the agent compares,
    for every industry in the game, what one asset share is worth (world.asset_prices) with
    what its capital goods cost (rules.build_cost x current prices): Tobin's q = value / cost.
    Only industries whose capital goods are for sale right now (and not claimed by other projects)
    count, so slow capital industries pace how much gets built. If the best q is at least
    rules.build_min_q, building beats buying, so it starts a project
    for as many shares as it can afford (at most MAX_PROJECT_SHARES, more for risk takers) and the
    capital goods on offer can build (available_shares), and works out the whole units of each
    capital good it needs.

    With a project: it goes out to buy the capital goods (economy.project_shortfall drives
    Navigate's "building" activity; it keeps them and won't sell them). As soon as it holds
    them all it uses them up and gets the new shares. Capital industries are slow (very low
    productivity), so this takes time. A project not done within rules.project_steps is dropped;
    whatever it bought stays in its inventory.
    """

    def on_step(self, agent, world):
        rules = world.rules
        if not rules.building_enabled:
            return
        if agent.project:
            self.progress(agent, world)
        elif rules.investing_enabled:
            self.plan(agent, world)

    def reinvest(self, agent, world, prices):
        """Retained earnings (company cash) build new capacity in an industry the agent already
        owns, the one worth most per unit of cost first. True if it started a project."""
        rules = world.rules
        if agent.company_cash < rules.min_investment:
            return False
        for good, q, cost in ranked_builds(world, prices, world.step_asset_prices()):
            if good not in agent.assets or not self.available(good, world, agent):
                continue
            shares = min(MAX_PROJECT_SHARES, agent.company_cash / cost, self.available_shares(good, world, agent),
                         build_room(world, good, q))
            if shares < MIN_PROJECT_SHARES:
                continue          # (not enough capital goods on offer, or room to grow, here: try the next)
            use_build_room(world, good, shares)
            economy.draw_company_cash(agent, shares * cost)
            need = {k: math.ceil(round(units * shares, 9)) for k, units in rules.build_cost[good].items()}
            agent.project = {"good": good, "shares": round(shares, 4), "need": need, "started": world.tick,
                             "q": round(q, 2), "borrowed": 0.0, "reinvested": round(shares * cost, 2)}
            refund_credit(world, agent, shares * cost, company=True)
            world.log(f"{agent.name} reinvested {shares * cost:.2f} of retained earnings: building "
                      f"{shares:.2f} more {good} asset(s), needs {economy.describe(need)}")
            return True
        return False

    def plan(self, agent, world):
        rules = world.rules
        banking = world.banking
        prices = world.current_prices()
        if self.reinvest(agent, world, prices):
            return
        deposits = sum(agent.deposits.values())
        # Deposits count as its money: it takes them out when it builds.
        # Only what is left after its budget (living costs and loan payments for budget_steps).
        spare = agent.money + deposits - budget_needed(agent, prices, world)
        if spare < rules.min_investment:
            return
        asset_prices = world.step_asset_prices()
        budget = min(spare, purchase_limit(agent, asset_prices, rules.capital_cash_ratio))
        owns_bank = any(b.owner_id == agent.id for b in banking.banks)
        # Best q first (the same for every agent this step); build the best one it can get. A new
        # bank also needs its founder's own minimum capital on top of the plant.
        best = None
        for good, best_q, best_cost in ranked_builds(world, prices, asset_prices):
            if good == "banking" and not owns_bank and spare - best_cost * MIN_PROJECT_SHARES < banking.min_capital:
                continue
            if self.available(good, world, agent) and build_room(world, good, best_q) >= MIN_PROJECT_SHARES:
                best = good
                break
        if best is None:
            return
        if best == "banking" and not owns_bank:
            budget = min(budget, spare - banking.min_capital)
        # Borrow what its own money doesn't cover, when the asset earns more than the loan costs.
        # Personality: risk appetite (0-1) sets how big it builds (up to 1 + 4 x appetite shares)
        # and whether it borrows for it: only agents with at least BORROW_APPETITE take a loan,
        # and only when the asset earns more than the loan costs.
        appetite = agent.personality.get("risk_appetite", 0.0)
        most = MAX_PROJECT_SHARES * (1 + ENTREPRENEUR_SCALE * appetite)
        # No bigger than the capital goods on offer now (the rest would wait on slow capital industries).
        most = min(most, self.available_shares(best, world, agent), build_room(world, best, best_q))
        wanted = most * best_cost
        borrowed = 0.0
        if (budget < wanted and appetite >= BORROW_APPETITE and banking.available(world)
                and asset_yield(best, world) > banking.loan_rate_now(world)):
            borrowed = banking.borrow(world, agent, wanted - budget, f"building {best}",
                                      extra_collateral=asset_prices[best] * most)
        shares = min(most, (budget + borrowed) / best_cost)
        if shares < MIN_PROJECT_SHARES:
            return
        use_build_room(world, best, shares)
        banking.cash_up(agent, cash_needed(agent, prices, rules) + shares * best_cost)
        need = {k: math.ceil(round(units * shares, 9)) for k, units in rules.build_cost[best].items()}
        agent.project = {"good": best, "shares": round(shares, 4), "need": need, "started": world.tick,
                         "q": round(best_q, 2), "borrowed": round(borrowed, 2)}
        refund_credit(world, agent, shares * best_cost)
        world.log(f"{agent.name} started building {shares:.2f} {best} asset(s) (worth {best_q:.1f}x their cost): "
                  f"needs {economy.describe(need)}" + (f", {borrowed:.2f} of it borrowed" if borrowed else ""))

    @staticmethod
    def available_shares(good, world, agent):
        """How many shares of ``good`` the capital goods on offer now could build: what other agents
        together have to spare (spare_table: worked out once per step) plus what the agent holds,
        less what other projects already claim, for the scarcest capital good it needs. Capital goods
        are slow to make, so this paces building."""
        claimed = claimed_capital_goods(world)
        most = math.inf
        for k, units in world.rules.build_cost[good].items():
            if units <= 0:
                continue
            on_offer = world.spare_total(k) - world.spare_table.get(k, {}).get(agent, 0)
            most = min(most, max(0.0, on_offer + agent.inventory.count(k) - claimed.get(k, 0)) / units)
        return most

    @staticmethod
    def available(good, world, agent):
        """Can the capital goods for the smallest project (MIN_PROJECT_SHARES of ``good``) be bought now?"""
        return Build.available_shares(good, world, agent) >= MIN_PROJECT_SHARES

    def progress(self, agent, world):
        project = agent.project
        if world.tick - project["started"] > world.rules.project_steps:
            agent.project = None
            world.log(f"{agent.name} gave up building {project['good']} assets (capital goods too slow to get)")
            return
        if any(agent.inventory.count(k) < units for k, units in project["need"].items()):
            return
        for k, units in project["need"].items():
            if units:
                agent.inventory.remove(k, units)
                agent.flow["invested"][k] = agent.flow["invested"].get(k, 0) + units
        good, shares = project["good"], project["shares"]
        agent.assets[good] = agent.assets.get(good, 0) + shares
        world.assets_built[good] = world.assets_built.get(good, 0) + shares
        agent.project = None
        world.log(f"{agent.name} built {shares:.2f} new {good} asset(s) from {economy.describe(project['need'])}"
                  f" in {world.tick - project['started']} steps; now owns {agent.assets[good]:.2f}")
