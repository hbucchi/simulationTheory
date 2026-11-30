"""Normal-cost prices and the national accounts they imply, for a capital intensity (no simulation).

    python calibrate_capital.py [INTENSITY ...] [--rate R] [--margin M] [--util U]

For each capital intensity (multiplier on the catalog's capital goods per asset share), solve the
normal-cost price system by fixed-point iteration, at a wage of 1:

    price[g] = (inputs[g] + wage / productivity[g] + (rate + depreciation[g]) x K per unit of g)
               x (1 + margin)

where K per unit = build cost of one share (capital goods x their prices) / (a year of one share's
output at `util` of capacity). Industries are sized as in the game (demand_sized_shares), and the
economy runs at the demand those sizes were made for (daily_use, including the capital goods that
replace worn plant). Prints, for the whole economy: K / Y (capital / a year of value added), labour
share of value added, gross and net return on capital, investment share of value added.
"""
import sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation.catalog import CAPITAL_GOODS, default_build_cost
from simulation import rules as R

args = sys.argv[1:]
opts = {"--rate": 0.08, "--margin": 0.1, "--util": 1.0, "--labour": R.LABOUR_INTENSITY, "--markup": 1.0}
vals = []
i = 0
while i < len(args):
    if args[i] in opts:
        opts[args[i]] = float(args[i + 1]); i += 2
    else:
        vals.append(float(args[i])); i += 1
rate, margin, util, lam, markup = opts["--rate"], opts["--margin"], opts["--util"], opts["--labour"], opts["--markup"]

base = R.Rules.from_dict({"agents": 200})
for intensity in vals or [1.0]:
    rules = R.Rules.from_dict({"agents": 200})
    rules.build_cost = {g: {k: v * intensity for k, v in default_build_cost(g, R._DEFAULT_LAYERS[g]).items()}
                        for g in R.GOODS}
    # Labour intensity: labour per unit and jobs per share x lam (instead of the game's constant).
    rules.productivity = {g: v * R.LABOUR_INTENSITY / lam for g, v in rules.productivity.items()}
    rules.asset_labor = {g: v / R.LABOUR_INTENSITY * lam for g, v in rules.asset_labor.items()}
    active = [g for g in rules.active_goods]
    order = sorted(active, key=rules.layer)
    prod = {g: rules.productivity[g] for g in active}
    out_share = {g: rules.asset_labor[g] * prod[g] for g in active}   # units per share per day at full staffing
    year = 12 * rules.month_steps
    prices = {g: 1.0 for g in active}
    for _ in range(200):
        new = {}
        for g in order:
            inputs = sum(u * new.get(k, prices[k]) for k, u in rules.inputs.get(g, {}).items())
            labour = 1.0 / prod[g] if prod[g] > 0 else 0.0
            k_share = sum(u * prices[k] for k, u in rules.build_cost.get(g, {}).items())
            k_unit = k_share / (out_share[g] * util * year) if out_share[g] > 0 else 0.0
            rental = (rate + rules.depreciation.get(g, 0.0)) * k_unit
            new[g] = (inputs + labour + rental) * (1 + margin) * markup
        diff = max(abs(new[g] - prices[g]) / prices[g] for g in active)
        prices = new
        if diff < 1e-9:
            break
    # Sizing: per-agent shares, with capital replacement demand (the game's demand_sized_shares).
    shares = R.demand_sized_shares(rules)
    units = R.daily_use(rules)          # what is consumed + used up as inputs per agent per day
    # Replacement of worn plant at these shares (units of capital goods per agent per day) and the
    # inputs those capital goods take, down the layers.
    repl = {k: 0.0 for k in active}
    for g in active:
        for k, u in rules.build_cost.get(g, {}).items():
            if k in repl:
                repl[k] += shares.get(g, 0.0) * rules.depreciation.get(g, 0.0) / year * u
    flow = {g: units.get(g, 0.0) + repl.get(g, 0.0) for g in active}
    for g in sorted(active, key=rules.layer, reverse=True):
        if g in CAPITAL_GOODS:
            for item, per in rules.inputs.get(g, {}).items():
                if item in flow:
                    flow[item] += repl.get(g, 0.0) * per
    va = sum(flow[g] * (prices[g] - sum(u * prices[k] for k, u in rules.inputs.get(g, {}).items())) for g in active)
    wages = sum(flow[g] / prod[g] for g in active if prod[g] > 0)
    K = sum(shares.get(g, 0.0) * sum(u * prices[k] for k, u in rules.build_cost.get(g, {}).items()) for g in active)
    dep = sum(shares.get(g, 0.0) * rules.depreciation.get(g, 0.0) / year
              * sum(u * prices[k] for k, u in rules.build_cost.get(g, {}).items()) for g in active)
    inv = sum(repl[k] * prices[k] for k in CAPITAL_GOODS if k in repl)
    # The consumer basket of an average agent per day (needs only, as daily_use's first part) and
    # what it costs: the real wage = a day's full work (labour capacity) / that cost.
    basket = {}
    from simulation import distributions
    for need in rules.consumer_needs:
        goods = rules.goods_for(need)
        plan = {g: R.BY_ID[g]["plan"] for g in goods if R.BY_ID[g]["plan"] > 0 and rules.need_of(g) == need}
        if not plan:
            plan = {g: 1.0 for g in goods}
        tot = sum(plan.values())
        for g, pl in plan.items():
            basket[g] = basket.get(g, 0.0) + distributions.mean(rules.rates[need]) * pl / tot / rules.relief(g, need)
    living = sum(u * prices[g] for g, u in basket.items())
    capacity = distributions.mean(rules.labor_capacity)
    cap_need = {g: round(shares.get(g, 0.0) * out_share[g] / max(1e-12, flow[g]), 2) for g in active if flow[g] > 0}
    print(f"labour x{lam:g} margin {margin:g} markup {markup:g} | real wage {capacity / living:4.2f} days  "
          f"labour needed {wages / capacity:4.0%} of capacity")
    print(f"intensity {intensity:5.1f}: K/Y {K / (va * year):5.2f}  labour share {wages / va:5.3f}  "
          f"gross return {(va - wages) / K * year:6.3f}  net return {(va - wages - dep) / K * year:6.3f}  "
          f"replacement investment / VA {inv / va:5.3f}  labour per agent-day {wages:5.3f}  "
          f"machinery {prices.get('machinery', 0):7.1f} construction {prices.get('construction', 0):7.1f} "
          f"water {prices.get('water', 0):6.2f} steel {prices.get('steel', 0):6.2f}")
    if len(vals) <= 1:
        short = sorted(((v, g) for g, v in cap_need.items() if v < 1.5))
        print("capacity / flow below 1.5:", short[:12])
