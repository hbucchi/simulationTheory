"""Session-3 evidence: one scenario, monthly rows plus the daily series needed for stylized-fact tests.
Usage: python scen3.py NAME SEED DAYS '{rules}'  -> prints JSON."""
import sys, json, time; sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.rules import Rules
name, seed, days, extra = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), json.loads(sys.argv[4])
w = World(seed=seed, rules=Rules.from_dict({"agents": 200, **extra})); w.spawn_random_agents()
rows, t0 = [], time.time()
acc = {"wages": 0.0, "income": 0.0, "output": 0.0, "consumed_value": 0.0, "gov_spent": 0.0}
for d in range(1, days + 1):
    w.step()
    h = w.recorder.history[-1]; p = h["prices"]
    acc["wages"] += h["income_sources"].get("wages", 0.0)
    acc["income"] += h["income"]
    acc["output"] += h["output_value"]
    acc["consumed_value"] += sum(h["consumed"][g] * p[g] for g in h["consumed"])
    acc["gov_spent"] += sum(w.government.step_spent.values()) - w.government.step_spent.get("debt_repaid", 0.0)
    if d % 30 == 0:
        g = w.government; b = h["labour_breakdown"]
        rows.append({"day": d, "alive": len(w.agents), "deaths": sum(s["deaths"] for s in w.recorder.history),
            "gdp_real": round(h["gdp_real"]), "gdp_nominal": round(h["gdp_nominal"]), "cpi": round(h["cpi"], 1),
            "inflation": round(h["inflation"], 3),
            "inflation_ann": None if h["inflation_annualised"] is None else round(h["inflation_annualised"], 3),
            "policy_rate": round((1 + g.min_rate) ** 360 - 1, 4), "expected_infl": round(w.expected_inflation, 3),
            "lf_unemp": round(h["lf_unemployment"], 3), "lf_particip": round(h["lf_participation"], 3),
            "unemp_units": round(h["unemployment"], 3), "wage": round(w.labor.wage, 1),
            "real_wage_days": round(h["real_wage_days"], 3), "labour_lost": round(b["lost"] / b["full_capacity"], 3),
            # month flows
            "labour_share_income": round(acc["wages"] / acc["income"], 3) if acc["income"] else None,
            "wages_to_output": round(acc["wages"] / acc["output"], 3) if acc["output"] else None,
            "consumption_to_output": round(acc["consumed_value"] / acc["output"], 3) if acc["output"] else None,
            "gov_to_output": round(acc["gov_spent"] / acc["output"], 3) if acc["output"] else None,
            "income_sources": {k: round(v) for k, v in h["income_sources"].items()},
            "gini_wealth": round(h["gini_wealth"], 3), "gini_income": round(h["gini_income"], 3),
            "top10_wealth": round(h["top10_wealth"], 3), "in_need_core": round(h["in_need_core"], 3),
            "need_survival": round(h["need_survival"], 3), "need_wellbeing": round(h["need_wellbeing"], 3),
            "built": round(sum(getattr(w, "assets_built", {}).values()), 1),
            "bank_loans": w.banking.to_dict(w)["loans"], "deposits": w.banking.to_dict(w)["deposits"],
            "treasury": round(g.treasury), "debt": round(g.debt.total), "approval": round(g.approval, 3),
            "owners": h["owners"], "smes": h["smes"], "money": round(h["money"])})
        acc = {k: 0.0 for k in acc}
print(json.dumps({"scenario": name, "seed": seed, "rules": extra, "rows": rows, "secs": round(time.time() - t0)}))
