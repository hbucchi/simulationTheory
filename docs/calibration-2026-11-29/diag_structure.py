"""Structural diagnostic: measure the economy the way a statistics office would (monthly).

    python diag_structure.py DAYS SEED ['{rules json}']

Per 30-day month:
- GDP (value added) = value of everything produced - value of intermediate inputs used up, at
  each day's prices (capital goods built into new plant are final output: investment).
- Labour share = gross wages (private + public, before salary tax) / value added.
- Capital stock = all asset shares x what one share costs to build today; K/Y = capital / a year
  of value added (annualised from the month).
- Return on capital = (value added - gross wages - depreciation) / capital, a year.
- Investment share = value of capital goods made / value added. Consumption share likewise.
- Jobs: labour capacity of all agents, job capacity of all assets (at full staffing), labour
  actually used (own business + hired + public), unemployment (ILO).
Prints one JSON row per month.
"""
import json, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.catalog import CAPITAL_GOODS
from simulation.rules import Rules

days, seed = int(sys.argv[1]), int(sys.argv[2])
extra = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
w = World(seed=seed, rules=Rules.from_dict({"agents": 200, **extra}))
w.spawn_random_agents()
tax_w = lambda: max(1e-9, 1 - w.government.tax_wage)
acc = None


def reset():
    return {"out": 0.0, "inputs": 0.0, "capital_made": 0.0, "consumed": 0.0, "wages_gross": 0.0, "gov_wages_gross": 0.0,
            "depreciation": 0.0, "labour_used": 0.0, "job_capacity": 0.0, "capacity": 0.0, "days": 0}


acc = reset()
dep0 = dict(getattr(w, "assets_depreciated", {}))
for d in range(1, days + 1):
    w.step()
    h = w.recorder.history[-1]
    p = h["prices"]
    acc["out"] += sum(h["produced"][g] * p[g] for g in h["produced"])
    acc["inputs"] += sum(h["used"][g] * p[g] for g in h["used"])
    acc["capital_made"] += sum(h["produced"][g] * p[g] for g in h["produced"] if g in CAPITAL_GOODS)
    acc["consumed"] += sum(h["consumed"][g] * p[g] for g in h["consumed"])
    acc["wages_gross"] += h["income_sources"].get("wages", 0.0) / tax_w()
    acc["gov_wages_gross"] += h["income_sources"].get("government", 0.0) / tax_w()
    L = w.labor.stats
    acc["labour_used"] += L["own_use"] + L["hired"] + L["gov_hired"]
    acc["job_capacity"] += L["job_capacity"]
    acc["capacity"] += sum(a.labor_capacity for a in w.agents)
    deps = getattr(w, "assets_depreciated", {})
    acc["depreciation"] += sum((deps.get(g, 0.0) - dep0.get(g, 0.0)) * (w.build_cost_money(g, p) or 0.0) for g in deps)
    dep0 = dict(deps)
    acc["days"] += 1
    if d % 30 == 0:
        va = acc["out"] - acc["inputs"]
        year = w.year_steps() / acc["days"]
        capital = 0.0
        for a in w.agents:
            for g, s in a.assets.items():
                capital += s * (w.build_cost_money(g, p) or 0.0)
        wages = acc["wages_gross"] + acc["gov_wages_gross"]
        profit = va - wages - acc["depreciation"]
        n = acc["days"]
        print(json.dumps({
            "day": d, "alive": len(w.agents),
            "gdp_va_month": round(va), "labour_share_va": round(wages / va, 3) if va > 0 else None,
            "capital": round(capital), "K_over_Y": round(capital / (va * year), 2) if va > 0 else None,
            "return_on_capital_year": round(profit * year / capital, 3) if capital > 0 else None,
            "investment_share": round(acc["capital_made"] / va, 3) if va > 0 else None,
            "consumption_share": round(acc["consumed"] / va, 3) if va > 0 else None,
            "depreciation_share": round(acc["depreciation"] / va, 3) if va > 0 else None,
            "labour_capacity": round(acc["capacity"] / n, 1), "job_capacity": round(acc["job_capacity"] / n, 1),
            "labour_used": round(acc["labour_used"] / n, 1),
            "unemployment_ilo": round(h["lf_unemployment"], 3), "in_need_core": round(h["in_need_core"], 3),
            "cpi": round(h["cpi"], 1), "wage": round(w.labor.wage, 1), "real_wage_days": round(h["real_wage_days"], 2),
            "deaths": sum(s["deaths"] for s in w.recorder.history),
        }), flush=True)
        acc = reset()
