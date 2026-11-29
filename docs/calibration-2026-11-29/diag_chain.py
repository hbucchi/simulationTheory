"""One supply chain at a given day: for each good, its owners' stock, usable jobs, profitability,
inputs on hand, price vs unit cost, and who else holds it.
    python diag_chain.py SEED DAY good [good ...]"""
import json, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.rules import Rules

seed, day, goods = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
w.spawn_random_agents()
for _ in range(day):
    w.step()
p = w.current_prices()
for g in goods:
    owners = [a for a in w.agents if a.assets.get(g, 0) > 0]
    holders = sorted(((a.inventory.count(g), a.id, bool(a.assets.get(g))) for a in w.agents if a.inventory.count(g)), reverse=True)[:8]
    print(json.dumps({"good": g, "price": round(p[g]), "unit_cost": round(w.unit_cost(g, p)),
                      "capital_cost": round(w.capital_cost_per_unit(g, p)), "input_cost": round(w.input_cost(g, p)),
                      "profitable": w.profitable.get(g), "stock_factor": round(w.stock_factor[g], 2),
                      "multiplier": round(w.price_multiplier[g], 2), "flows": [round(x, 2) for x in w.market_flows.get(g, ())],
                      "sell_through": round(w.sell_through.get(g, 1), 2),
                      "spare_total": round(sum(w.spare_table.get(g, {}).values()), 1),
                      "holders(units,id,owner)": holders}))
    for a in owners[:6]:
        print("   owner", a.id, json.dumps({"shares": round(a.assets[g], 2), "held": a.inventory.count(g),
              "usable_jobs": round(w.usable_jobs(a, g), 3), "labor_need": round(a.labor_need, 3),
              "inputs": {k: a.inventory.count(k) for k in w.rules.inputs.get(g, {})},
              "input_target": {k: economy.input_target(a, k, w.rules) for k in w.rules.inputs.get(g, {})},
              "money": round(economy.money_of(a)), "other_assets": sorted(a.assets)[:6]}))
