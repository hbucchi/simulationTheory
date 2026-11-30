"""Why do agents die in year 1 after the labour-intensity calibration? (every 15 days from day 210)
    python diag_deaths2.py SEED DAYS"""
import json, sys, statistics
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.rules import Rules

seed, days = int(sys.argv[1]), int(sys.argv[2])
w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
w.spawn_random_agents()
for d in range(1, days + 1):
    w.step()
    if d % 15 == 0 and d >= 210:
        h = w.recorder.history[-1]; L = w.labor.stats; p = w.current_prices(); A = w.agents
        recent = list(w.recorder.history)[-15:]
        made = {g: round(sum(s["produced"][g] for s in recent) / 15, 2) for g in ("water", "food", "grain", "beverages", "fast_food", "meals")}
        eaten = {g: round(sum(s["consumed"][g] for s in recent) / 15, 2) for g in ("water", "food", "grain", "beverages", "fast_food", "meals")}
        # labour by industry (own + hired) via employers is not stored; use jobs funded per good
        jobs = {}
        for a in A:
            for g in a.assets:
                jobs[g] = jobs.get(g, 0.0) + w.usable_jobs(a, g)
        top_jobs = sorted(((round(v, 1), g) for g, v in jobs.items()), reverse=True)[:8]
        dead = [e["message"] for e in w.events if "died" in e["message"]][-3:]
        owners = [a for a in A if a.assets]
        print(json.dumps({"day": d, "alive": len(A), "deaths": {c: sum(s.get(c, 0) for s in w.recorder.history) for c in ("deaths_hunger", "deaths_thirst", "deaths_health")},
                          "need_by": h["need_by"], "wage": round(w.labor.wage, 1), "gap": round(L.get("wage_gap", 0), 3),
                          "wanted": round(L["wanted"], 1), "offered": round(L["offered"], 1), "hired": round(L["hired"], 1),
                          "own": round(L["own_use"], 1), "gov": round(L["gov_hired"], 1), "autonomous": round(L["breakdown"]["autonomous"], 1),
                          "prices": {g: round(p[g]) for g in ("water", "food", "beverages", "meals", "software")},
                          "made": made, "eaten": eaten, "usable_jobs_top": top_jobs,
                          "median_money": round(sorted(economy.money_of(a) for a in A)[len(A) // 2]),
                          "median_money_owners": round(statistics.median(economy.money_of(a) for a in owners)) if owners else None,
                          "real_wage_days": round(h["real_wage_days"], 2), "treasury": round(w.government.treasury),
                          "safety_net_funded": [round(x.funded, 2) for x in w.government.policies.items],
                          "last_deaths": dead}), flush=True)
