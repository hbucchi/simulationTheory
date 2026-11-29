"""What players see after a settled start: CPI range and monthly inflation (headline and core) over the
first DAYS days of play, deaths before and after takeover.
    python diag_settled.py DAYS SEED [SEED ...]"""
import json, multiprocessing as mp, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.rules import Rules


def run(args):
    seed, days = args
    w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
    w.spawn_random_agents()
    w.settle()
    before = sum(s["deaths"] for s in w.recorder.history)
    months = []
    lo, hi = 1e9, 0.0
    for d in range(1, days + 1):
        w.step()
        h = w.recorder.history[-1]
        lo, hi = min(lo, h["cpi"]), max(hi, h["cpi"])
        if d % 30 == 0:
            months.append({"month": d // 30, "cpi": round(h["cpi"], 1),
                           "headline": None if h["inflation_policy"] is None else round(h["inflation_policy"], 3),
                           "core": None if h["inflation_core"] is None else round(h["inflation_core"], 3),
                           "need": h["in_need_core"], "unemp": round(h["lf_unemployment"], 3)})
    after = sum(s["deaths"] for s in w.recorder.history) - before
    return {"seed": seed, "settled_at": w.settled_at, "deaths_settling": before, "deaths_play": after,
            "cpi_range_play": [round(lo, 1), round(hi, 1)], "months": months}


if __name__ == "__main__":
    days, seeds = int(sys.argv[1]), [int(s) for s in sys.argv[2:]]
    with mp.Pool(min(4, len(seeds))) as pool:
        for r in pool.map(run, [(s, days) for s in seeds]):
            print(json.dumps(r))
