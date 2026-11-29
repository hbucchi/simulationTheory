"""Per industry: a year of value added per share vs what a share costs to build (industry K/Y), and q.
    python diag_q.py SEED DAYS"""
import json, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.rules import Rules

seed, days = int(sys.argv[1]), int(sys.argv[2])
w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
w.spawn_random_agents()
for d in range(1, days + 1):
    w.step()
p = w.current_prices()
ap = w.asset_prices(p)
year = w.year_steps()
rows = []
shares = {}
for a in w.agents:
    for g, s in a.assets.items():
        shares[g] = shares.get(g, 0.0) + s
for g in w.rules.active_goods:
    cost = w.build_cost_money(g, p)
    if not cost:
        continue
    out = w.asset_output(g, 1)
    va = out * w.value_added(g, p)
    wages = w.asset_jobs(g, 1) * p["labor"] * w.contract_wage_multiplier()
    rows.append({"g": g, "shares": round(shares.get(g, 0), 1), "out_per_share_day": round(out, 3),
                 "price": round(p[g], 1), "va_per_share_year": round(va * year), "wages_per_share_year": round(wages * year),
                 "build_cost": round(cost), "K_over_VA": round(cost / (va * year), 2) if va > 0 else None,
                 "q": round(ap[g] / cost, 1), "sell_through": round(w.sell_through.get(g, 1.0), 2),
                 "eff_return_year": round(w.government.effective_return(w.rules, g) * year, 3),
                 "stock_f": round(w.stock_factor[g], 2), "mult": round(w.price_multiplier[g], 2), "unit_cost": round(w.unit_cost(g, p), 1), "input_cost": round(w.input_cost(g, p), 1), "life": w.rules.shelf_life.get(g, 0)})
rows.sort(key=lambda r: -r["shares"])
for r in rows:
    print(json.dumps(r))
print("wage", round(p["labor"], 1), "mult", round(w.contract_wage_multiplier(), 3))
