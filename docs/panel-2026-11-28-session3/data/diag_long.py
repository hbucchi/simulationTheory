"""Why does the no-bonds economy blow up after day 300? Rows every 15 days from day 270 to 510 (seed 11)."""
import sys, json, statistics; sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.rules import Rules
w = World(seed=11, rules=Rules.from_dict({"agents": 200, "savings_to_bonds": False})); w.spawn_random_agents()
spent = {}
deaths = {}
rows = []
for d in range(1, 511):
    w.step()
    for k, v in w.government.step_spent.items():
        spent[k] = spent.get(k, 0.0) + v
    for p in w.government.policies.items:
        spent["policy:" + p.name] = spent.get("policy:" + p.name, 0.0) + (p.daily[-1] if p.daily else 0.0)
    h = w.recorder.history[-1]
    for c in ("deaths_hunger", "deaths_thirst", "deaths_health"):
        deaths[c] = deaths.get(c, 0) + h.get(c, 0)
    if d >= 270 and d % 15 == 0:
        L, lab = w.labor.stats, w.labor
        prices = w.current_prices()
        months = sorted(getattr(a, "months_left", 0) for a in w.agents)
        rows.append({"day": d, "alive": len(w.agents), "deaths": dict(deaths), "wage": round(lab.wage, 1),
                     "streak_days": lab.wage_streak_days, "streak_dir": lab.wage_streak_dir,
                     "wanted": round(L["wanted"], 1), "offered": round(L["offered"], 1), "hired": round(L["hired"], 1),
                     "food": round(prices["food"], 1), "water": round(prices["water"], 1), "cpi": round(h["cpi"], 1),
                     "money": round(h["money"]), "treasury": round(w.government.treasury),
                     "gov_spent_15d": {k: round(v) for k, v in spent.items() if v > 1},
                     "tax_15d": round(sum(w.government.revenue_days[-15:])),
                     "median_months_left": round(months[len(months) // 2], 2) if months else None,
                     "participation": round(h["lf_participation"], 2), "real_wage_days": round(h["real_wage_days"], 2),
                     "labour_lost": round(h["labour_breakdown"]["lost"] / h["labour_breakdown"]["full_capacity"], 2)})
        spent = {}
json.dump(rows, open("diag_long.json", "w"), indent=1)
for r in rows:
    print(r)
