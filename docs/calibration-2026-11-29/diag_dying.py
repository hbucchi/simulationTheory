"""Who is about to die of thirst, and why can't they get water? (seed 13, day 300-320)"""
import sys, json
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.rules import Rules

w = World(seed=13, rules=Rules.from_dict({"agents": 200}))
w.spawn_random_agents()
for d in range(1, 321):
    w.step()
    if d in (300, 310, 320):
        r = w.rules
        radius = r.trade_radius if r.trade_radius > 0 else float("inf")
        rows = []
        for a in w.agents:
            if a.thirst < 0.85:
                continue
            spare_water = {g: sum(v for s, v in w.spare_table.get(g, {}).items() if s is not a and a.distance_to(s) <= radius)
                           for g in r.goods_for("thirst")}
            rows.append({"id": a.id, "thirst": round(a.thirst, 2), "money": round(economy.money_of(a)),
                         "holds": {g: a.inventory.count(g) for g in r.goods_for("thirst") if a.inventory.count(g)},
                         "sold": round(a.labor_sold, 3), "capacity": round(a.capacity_now, 3), "offered": round(a.offered, 3),
                         "auto": round(getattr(a, "subsistence_labor", 0), 3), "prefers_auto": getattr(a, "prefers_autonomy", None),
                         "owner": bool(a.assets), "spare_water_in_reach": {g: round(v, 1) for g, v in spare_water.items() if v},
                         "activity": getattr(a, "activity", None)})
        total_spare = {g: round(sum(w.spare_table.get(g, {}).values()), 1) for g in r.goods_for("thirst")}
        print(json.dumps({"day": d, "thirsty_085": len(rows), "spare_water_total": total_spare, "sample": rows[:8]}), flush=True)
