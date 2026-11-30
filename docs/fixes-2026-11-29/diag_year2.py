"""What goes wrong around days 450-510? (seed 11, every 15 days from day 390)"""
import sys, json, statistics; sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.rules import Rules
w = World(seed=11, rules=Rules.from_dict({"agents": 200, "interest_saving_elasticity": 1, "stock_adjust_speed": 0.01})); w.spawn_random_agents()
rows = []
for d in range(1, 541):
    w.step()
    if d % 15 == 0 and d >= 390:
        h = w.recorder.history[-1]; g = w.government; A = w.agents
        rows.append({"day": d, "need_by": h["need_by"], "homeless": w.housing.to_dict(w)["homeless"] if w.rules.housing_enabled else None,
                     "houses": len(w.housing.houses) if w.rules.housing_enabled else None,
                     "treasury": round(g.treasury), "tax_15d": round(sum(g.revenue_days[-15:])),
                     "spend_15d": {k: round(sum(d_.get(k, 0) for d_ in g.spend_by_day[-15:])) for k in ("public_works", "benefits", "transfers", "interest")},
                     "policies": [(p.name, round(p.funded, 2), round(sum(p.daily[-15:]))) for p in g.policies.items],
                     "median_money": round(sorted(economy.money_of(a) for a in A)[len(A) // 2]),
                     "food": round(w.current_prices()["food"]), "water": round(w.current_prices()["water"]),
                     "housing_price": round(w.housing.price(w)) if w.rules.housing_enabled else None,
                     "mean_shelter": round(statistics.mean(a.shelter for a in A), 2), "mean_health": round(statistics.mean(a.health for a in A), 2),
                     "mean_thirst": round(statistics.mean(a.thirst for a in A), 2), "mean_hunger": round(statistics.mean(a.hunger for a in A), 2),
                     "job_capacity": round(w.labor.stats["job_capacity"], 1), "hired": round(w.labor.stats["hired"], 1),
                     "auto": round(w.labor.stats["breakdown"]["autonomous"], 1)})
json.dump(rows, open("/home/user/simulationTheory/docs/fixes-2026-11-29/diag_year2.json", "w"), indent=1)
for r in rows: print(r)
