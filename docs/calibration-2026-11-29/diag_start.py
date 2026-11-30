"""What moves prices in the first months? Every 10 days: CPI, and for the consumer basket the average
(by consumption value) of the inventory factor, the markup multiplier and the share of the price that is
the cost of capital; stock held vs the inventory target; starting stock left; building projects.
    python diag_start.py SEED DAYS"""
import json, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.catalog import CAPITAL_GOODS
from simulation.rules import Rules

seed, days = int(sys.argv[1]), int(sys.argv[2])
w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
w.spawn_random_agents()
for d in range(1, days + 1):
    w.step()
    if d % 10:
        continue
    h = w.recorder.history[-1]
    p = h["prices"]
    recent = list(w.recorder.history)[-10:]
    weight = {g: sum(s["consumed"].get(g, 0) for s in recent) * p[g] for g in w.rules.active_goods}
    tot = sum(weight.values()) or 1
    avg = lambda f: sum(weight[g] * f(g) for g in weight) / tot
    cap_share = avg(lambda g: w.capital_cost_per_unit(g, w._dep_prices or p) / p[g] if p[g] > 0 else 0)
    held = {g: sum(a.inventory.count(g) for a in w.agents) for g in w.rules.active_goods}
    cap_goods = {g: round(p[g]) for g in CAPITAL_GOODS}
    print(json.dumps({"day": d, "cpi": round(h["cpi"], 1), "wage": round(w.labor.wage, 1),
                      "stock_factor": round(avg(lambda g: w.stock_factor[g]), 3),
                      "multiplier": round(avg(lambda g: w.price_multiplier[g]), 3),
                      "capital_share_of_price": round(cap_share, 3),
                      "at_floor_share": round(avg(lambda g: 1.0 if w.at_cost_floor.get(g) else 0.0), 2),
                      "held_vs_flow_days": round(sum(held[g] * p[g] for g in held) / max(1e-9, sum(
                          w.market_flows[g][0] * p[g] for g in held)), 1),
                      "capital_goods_prices": cap_goods, "projects": sum(1 for a in w.agents if a.project),
                      "in_need_core": h["in_need_core"]}), flush=True)
