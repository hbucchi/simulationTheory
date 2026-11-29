"""Do the fiscal levers do what they say? Settle, switch one lever on, run DAYS days.
    python diag_levers.py DAYS SEED"""
import json, multiprocessing as mp, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.rules import Rules

LEVERS = {
    "baseline": {},
    "wage_subsidy_30": {"wage_subsidy": 0.3},
    "investment_credit_30": {"investment_credit": 0.3},
    "infrastructure_10": {"public_works_output": "infrastructure", "labor_purchase": 10.0},
}


def run(args):
    name, days, seed = args
    w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
    w.spawn_random_agents()
    w.settle()
    for k, v in LEVERS[name].items():
        w.government.set(k, v)
    debt0, built0 = w.government.debt.total, sum(w.assets_built.values())
    gdp = inv = labour = 0.0
    for _ in range(days):
        w.step()
        h = w.recorder.history[-1]
        p = h["prices"]
        gdp += sum((h["produced"][g] - h["used"][g]) * p[g] for g in economy.GOODS)
        inv += sum(h["invested"][g] * p[g] for g in economy.GOODS)
        L = w.labor.stats
        labour += L["own_use"] + L["hired"] + L["gov_hired"]
    hist = list(w.recorder.history)[-days:]
    return {"lever": name, "gdp_day": round(gdp / days), "investment_share": round(inv / gdp, 3),
            "labour_used": round(labour / days, 1), "wage_end": round(w.labor.wage, 1),
            "real_wage": round(sum(h["real_wage_days"] for h in hist) / days, 2),
            "deprivation": round(sum(h["in_need_core"] for h in hist) / days, 3),
            "shares_built": round(sum(w.assets_built.values()) - built0, 1),
            "subsidies_paid": round(w.government.spent["subsidies"]),
            "productivity_boost": round(w.infra_factor - 1, 4), "debt_change": round(w.government.debt.total - debt0),
            "cpi_end": round(hist[-1]["cpi"], 1), "deaths": sum(h["deaths"] for h in hist)}


if __name__ == "__main__":
    days, seed = int(sys.argv[1]), int(sys.argv[2])
    with mp.Pool(4) as pool:
        for r in pool.map(run, [(n, days, seed) for n in LEVERS]):
            print(json.dumps(r))
