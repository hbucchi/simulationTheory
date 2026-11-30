"""Where does labour go while the wage soars (no-bonds economy, seed 11)?"""
import sys, json; sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.rules import Rules
w = World(seed=11, rules=Rules.from_dict({"agents": 200, "savings_to_bonds": False})); w.spawn_random_agents()
out = []
for d in range(1, 451):
    w.step()
    if d in (150, 300, 400, 450):
        b = w.labor.stats["breakdown"]; h = w.recorder.history[-1]
        holders = [a for a in w.agents if a.assets]
        out.append({"day": d, "breakdown": {k: round(v, 1) for k, v in b.items()}, "lf": h["lf"],
                    "agents_with_assets": len(holders),
                    "median_shares_of_holders": round(sorted(sum(a.assets.values()) for a in holders)[len(holders) // 2], 2) if holders else 0})
json.dump(out, open("diag_supply.json", "w"), indent=1)
for r in out: print(r)
