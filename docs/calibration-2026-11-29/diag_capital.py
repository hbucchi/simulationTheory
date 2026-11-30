"""Why is the capital stock shrinking? Shares, building projects and capital-goods output over time.
    python diag_capital.py SEED DAYS"""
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
    if d % 30 == 0:
        p = w.current_prices()
        shares = {}
        for a in w.agents:
            for g, s in a.assets.items():
                shares[g] = shares.get(g, 0.0) + s
        recent = list(w.recorder.history)[-30:]
        made = {g: round(sum(s["produced"][g] for s in recent) / 30, 3) for g in CAPITAL_GOODS if g in w.rules.active_goods}
        projects = [a.project for a in w.agents if a.project]
        L = w.labor.stats
        cap_jobs = {g: round(sum(w.usable_jobs(a, g) for a in w.agents if g in a.assets), 2) for g in made}
        cap_full = {g: round(w.asset_jobs(g, shares.get(g, 0.0)), 2) for g in made}
        ap = w.asset_prices(p)
        q = sorted(((round(ap[g] / (w.build_cost_money(g, p) or 1), 1), g) for g in w.rules.active_goods if w.build_cost_money(g, p)), reverse=True)[:5]
        print(json.dumps({"day": d, "total_shares": round(sum(shares.values()), 1),
                          "capital_goods_shares": {g: round(shares.get(g, 0), 2) for g in made},
                          "capital_goods_made_per_day": made, "jobs_usable": cap_jobs, "jobs_full": cap_full,
                          "capital_goods_prices": {g: round(p[g]) for g in made},
                          "projects": len(projects), "project_needs": [x["need"] for x in projects[:3]],
                          "built_total": round(sum(getattr(w, "assets_built", {}).values()), 2),
                          "depreciated_total": round(sum(w.assets_depreciated.values()), 2),
                          "best_q": q, "wanted": round(L["wanted"], 1), "offered": round(L["offered"], 1),
                          "wage_gap": round(L.get("wage_gap", 0), 3)}), flush=True)
