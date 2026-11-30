"""Why do agents die between days 300 and 480 after the fixes? (seed 12, every 15 days)."""
import sys, json, statistics; sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.rules import Rules
w = World(seed=12, rules=Rules.from_dict({"agents": 200})); w.spawn_random_agents()
rows = []
for d in range(1, 331):
    w.step()
    if d % 15 == 0 and d >= 150:
        L = w.labor.stats; b = L["breakdown"]; p = w.current_prices(); h = w.recorder.history[-1]
        A = w.agents
        rows.append({"day": d, "alive": len(A), "deaths": sum(s["deaths"] for s in w.recorder.history),
            "by_cause": {c: sum(s.get(c, 0) for s in w.recorder.history) for c in ("deaths_hunger", "deaths_thirst", "deaths_health")},
            "job_capacity": round(L["job_capacity"], 1), "wanted": round(L["wanted"], 1), "offered": round(L["offered"], 1),
            "hired": round(L["hired"], 1), "gov_hired": round(L["gov_hired"], 1), "chose_autonomy": L.get("chose_autonomy"),
            "autonomous": round(b["autonomous"], 1), "lost": round(b["lost"], 1), "capacity_now": round(L["capacity"], 1),
            "lost_by": {k: round(v, 1) for k, v in L["lost_by"].items() if v > 0.5},
            "food": round(p["food"]), "water": round(p["water"]), "wage": round(w.labor.wage),
            "median_money": round(sorted(economy.money_of(a) for a in A)[len(A) // 2]),
            "mean_hunger": round(statistics.mean(a.hunger for a in A), 2), "mean_thirst": round(statistics.mean(a.thirst for a in A), 2),
            "mean_health": round(statistics.mean(a.health for a in A), 2), "mean_sleep": round(statistics.mean(a.sleep for a in A), 2),
            "treasury": round(w.government.treasury), "gov_spent_today": {k: round(v) for k, v in w.government.step_spent.items() if v},
            "safety_net_funded": [round(x.funded, 2) for x in w.government.policies.items]})
json.dump(rows, open("/home/user/simulationTheory/docs/fixes-2026-11-29/diag_deaths.json", "w"), indent=1)
for r in rows: print(r)
