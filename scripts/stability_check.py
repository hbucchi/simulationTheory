"""Long-run stability check (panel item S-09): run the default economy on several seeds and fail if it
collapses without any shock. Too slow for the unit tests (about a minute per seed-year at 200 agents).

    python scripts/stability_check.py [DAYS] [SEEDS...]      # default: 360 days, seeds 11 12 13

Checks, for every seed: nobody dies; the wage moves less than its yearly cap allows; the price index
stays within 40-250 (base 100); no spending is paid without cash.
"""
import json, multiprocessing as mp, sys, time
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
from simulation import World
from simulation.rules import Rules


def run(args):
    seed, days = args
    w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
    w.spawn_random_agents()
    w0, lo, hi, t0 = w.labor.wage, 1e9, 0.0, time.time()
    for d in range(days):
        w.step()
        if d >= w.rules.cpi_warmup_days:
            cpi = w.recorder.history[-1]["cpi"]
            lo, hi = min(lo, cpi), max(hi, cpi)
    deaths = sum(s["deaths"] for s in w.recorder.history)
    years = days / w.year_steps()
    cap = (1 + w.rules.wage_growth_cap) ** years
    problems = []
    if deaths:
        problems.append(f"{deaths} deaths")
    if not (1 / cap <= w.labor.wage / w0 <= cap):
        problems.append(f"wage moved {w.labor.wage / w0:.2f}x")
    if lo < 40 or hi > 250:
        problems.append(f"CPI range {lo:.0f}-{hi:.0f}")
    if w.government.unfunded:
        problems.append(f"unfunded spending {w.government.unfunded}")
    return {"seed": seed, "days": days, "deaths": deaths, "wage_change": round(w.labor.wage / w0, 3),
            "cpi_range": [round(lo, 1), round(hi, 1)], "problems": problems, "secs": round(time.time() - t0)}


if __name__ == "__main__":
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 360
    seeds = [int(s) for s in sys.argv[2:]] or [11, 12, 13]
    with mp.Pool(min(4, len(seeds))) as pool:
        results = pool.map(run, [(s, days) for s in seeds])
    print(json.dumps(results, indent=1))
    sys.exit(1 if any(r["problems"] for r in results) else 0)
