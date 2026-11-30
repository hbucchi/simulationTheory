"""Capital goods and their supply chain over time: price vs normal cost, inventory, output, q.
    python diag_capgoods.py SEED DAYS [EVERY]"""
import json, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.rules import Rules

seed, days = int(sys.argv[1]), int(sys.argv[2])
every = int(sys.argv[3]) if len(sys.argv) > 3 else 30
w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
w.spawn_random_agents()
CHAIN = ("machinery", "construction", "steel", "cement", "lumber", "ore", "coal", "stone", "wood")
for d in range(1, days + 1):
    w.step()
    if d % every:
        continue
    p = w.current_prices()
    recent = list(w.recorder.history)[-30:]
    shares, held = {}, {}
    for a in w.agents:
        for g, s in a.assets.items():
            shares[g] = shares.get(g, 0.0) + s
        for g in CHAIN:
            held[g] = held.get(g, 0) + a.inventory.count(g)
    rows = {}
    for g in CHAIN:
        out = w.asset_output(g, shares.get(g, 0.0))
        made = sum(s["produced"][g] for s in recent) / len(recent)
        used = sum(s["used"].get(g, 0) + s["consumed"].get(g, 0) for s in recent) / len(recent)
        normal = (w.unit_cost(g, p) + w.capital_cost_per_unit(g, p)) * 1.1
        rows[g] = {"p/normal": round(p[g] / normal, 2), "sf": round(w.stock_factor[g], 2), "floor": bool(w.at_cost_floor.get(g)),
                   "cap": round(out, 2), "made": round(made, 2), "used": round(used, 2), "held": held[g],
                   "spare": round(sum(w.spare_table.get(g, {}).values()), 1), "profitable": w.profitable.get(g)}
    ap = w.asset_prices(p)
    q = {g: round(ap[g] / c, 2) for g in w.rules.active_goods if (c := w.build_cost_money(g, p))}
    best = sorted(q.items(), key=lambda t: -t[1])[:6]
    projects = [a.project for a in w.agents if a.project]
    print(json.dumps({"day": d, "chain": rows, "best_q": best, "median_q": sorted(q.values())[len(q) // 2],
                      "projects": len(projects), "project_goods": sorted({x["good"] for x in projects}),
                      "built": round(sum(w.assets_built.values()), 1) if hasattr(w, "assets_built") else None,
                      "wage": round(w.labor.wage, 1), "planning_rate_year": round((1 + (w.government.planning_rate or 0)) ** 360 - 1, 4)}),
          flush=True)
