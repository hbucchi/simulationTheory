"""Session-5 evidence: the default economy after a settled start, DAYS days of play, per seed: monthly
series and the model-health card at the end.
    python run_default.py DAYS SEED [SEED ...]"""
import json, multiprocessing as mp, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.health import model_health
from simulation.rules import Rules


def run(args):
    seed, days = args
    w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
    w.spawn_random_agents()
    w.settle()
    months = []
    for d in range(1, days + 1):
        w.step()
        if d % 30 == 0:
            h = w.recorder.history[-1]
            g = w.government
            months.append({"month": d // 30, "cpi": round(h["cpi"], 1), "inflation_core": h["inflation_core"],
                           "unemployment": round(h["lf_unemployment"], 3), "deprivation": h["in_need_core"],
                           "real_wage": round(h["real_wage_days"], 2), "wage": round(w.labor.wage, 1),
                           "policy_rate": round((1 + g.min_rate) ** 360 - 1, 4), "approval": round(g.approval, 3),
                           "treasury": round(g.treasury), "debt": round(g.debt.total),
                           "top10_wealth": round(h["top10_wealth"], 3), "poverty": round(h["poverty_relative"], 3),
                           "deaths_total": sum(s["deaths"] for s in w.recorder.history)})
    health = model_health(w)
    return {"seed": seed, "days": days, "months": months,
            "health": {r["key"]: [None if r["value"] is None else round(r["value"], 3), r["grade"]] for r in health["rows"]},
            "counts": health["counts"]}


if __name__ == "__main__":
    days, seeds = int(sys.argv[1]), [int(s) for s in sys.argv[2:]]
    with mp.Pool(min(4, len(seeds))) as pool:
        for r in pool.map(run, [(s, days) for s in seeds]):
            print(json.dumps(r), flush=True)
