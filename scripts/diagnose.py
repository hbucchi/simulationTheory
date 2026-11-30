"""Diagnose the default economy: settle, play a year, and print the model-health facts plus the dynamics behind
them (price path, waste, inventory signals, where labour goes, who spends). Seeds run in parallel.

    python scripts/diagnose.py [days] [seed ...]          (default: 360 days, seeds 21 22 23 24)
    python scripts/diagnose.py 360 21 22 -- key=value ...  (rule overrides, e.g. produce_to_demand=true)
"""
import json
import multiprocessing as mp
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simulation import economy  # noqa: E402
from simulation.health import TARGETS, grade, measure  # noqa: E402
from simulation.rules import Rules  # noqa: E402


def run(args):
    seed, days, overrides = args
    from simulation.world import World
    r = Rules()
    r.agents = 200
    for k, v in overrides.items():
        setattr(r, k, v)
    w = World(seed=seed, rules=r)
    w.spawn_random_agents()
    w.settle()
    start = len(w.recorder.history)
    wage0 = w.labor.wage
    for _ in range(days):
        w.step()
        if not w.agents:
            break
    hist = list(w.recorder.history)[start:]
    values, _ = measure(w, window=min(days, 90))
    out = {"facts": values, "alive": len(w.agents), "deaths": sum(h["deaths"] for h in hist), "settled_at": w.settled_at}
    out["cpi_months"] = [round(h["cpi"], 1) for h in hist[29::30]]
    path = [100.0] + out["cpi_months"]
    out["cpi_vol"] = statistics.pstdev([path[i] / path[i - 1] - 1 for i in range(1, len(path))]) if len(path) > 2 else None
    # As statistics offices publish it: the month's average price level (prices collected through the month).
    avg = [statistics.mean(h["cpi"] for h in hist[i:i + 30]) for i in range(0, len(hist) - 29, 30)]
    out["cpi_vol_avg"] = statistics.pstdev([avg[i] / avg[i - 1] - 1 for i in range(1, len(avg))]) if len(avg) > 2 else None
    out["wage_growth"] = w.labor.wage / wage0 - 1
    monthly_u = [statistics.mean(h["lf_unemployment"] for h in hist[i:i + 30]) for i in range(0, len(hist) - 29, 30)]
    out["u_year"] = statistics.mean(h["lf_unemployment"] for h in hist)
    out["u_swing"] = statistics.pstdev(monthly_u) if len(monthly_u) > 1 else 0.0
    gdp = sum((h["produced"][g] - h["used"][g]) * h["prices"][g] for h in hist for g in economy.GOODS)
    waste = sum(h["expired"].get(g, 0) * h["prices"][g] for h in hist for g in economy.GOODS)
    out["waste_gdp"] = waste / gdp if gdp else None
    lb = [h["labour_breakdown"] for h in hist[-90:]]
    tot = lambda k: sum(x.get(k, 0) for x in lb)
    used = tot("own_business") + tot("hired_private") + tot("hired_public") + tot("autonomous")
    out["labour"] = {k: round(tot(k) / used, 3) for k in ("own_business", "hired_private", "hired_public", "autonomous")} if used else {}
    from simulation.catalog import CAPITAL_GOODS, OWN_USE_GOODS
    ratios = [f[2] / f[0] for g, f in w.market_flows.items()
              if f[0] > 0 and g not in CAPITAL_GOODS and g not in OWN_USE_GOODS and g != "housing"]
    out["overcapacity"] = statistics.median(ratios) if ratios else None
    out["stock_factor"] = round(statistics.mean(w.stock_factor[g] for g in w.rules.active_goods), 3)
    out["markup"] = round(statistics.mean(w.price_multiplier[g] for g in w.rules.active_goods), 3)
    year = w.year_steps()
    out["policy_rate"] = (1 + w.government.min_rate) ** year - 1
    # (owners vs the rest: share of money)
    owners = [a for a in w.agents if a.assets]
    rest = [a for a in w.agents if not a.assets]
    out["money_owners_share"] = round(sum(economy.money_of(a) for a in owners) /
                                      max(1e-9, sum(economy.money_of(a) for a in w.agents)), 3)
    return seed, out


def main():
    argv = sys.argv[1:]
    overrides = {}
    if "--" in argv:
        i = argv.index("--")
        for kv in argv[i + 1:]:
            k, v = kv.split("=", 1)
            overrides[k] = json.loads(v)
        argv = argv[:i]
    days = int(argv[0]) if argv else 360
    seeds = [int(s) for s in argv[1:]] or [21, 22, 23, 24]
    with mp.Pool(min(4, len(seeds))) as pool:
        results = pool.map(run, [(s, days, overrides) for s in seeds])
    greens = []
    for seed, out in results:
        f = out["facts"]
        g = sum(1 for k, (lab, unit, gr, am, _) in TARGETS.items() if f.get(k) is not None and grade(f[k], gr, am) == "green")
        greens.append(g)
        print(f"seed {seed}: settled at day {out['settled_at']}, alive {out['alive']} deaths {out['deaths']} green {g}/12  wage {out['wage_growth']:+.3f}  "
              f"u-year {out['u_year']:.3f} u-swing {out['u_swing']:.3f}  rate {out['policy_rate']:.3f}  waste/GDP {out['waste_gdp']:.3f}  stock {out['stock_factor']}  markup {out['markup']}")
        print("   cpi by month", out["cpi_months"], f" monthly sd {out['cpi_vol'] * 100:.1f}%" if out["cpi_vol"] is not None else "")
        print("   labour", out["labour"],
              " owners' share of money", out["money_owners_share"])
        print("   " + "  ".join(f"{k}={'-' if f[k] is None else round(f[k], 3)}({grade(f[k], gr, am)[0] if f[k] is not None else '-'})"
                                for k, (lab, unit, gr, am, _) in TARGETS.items()))
    print("mean green", statistics.mean(greens), " mean u-year", round(statistics.mean(o["u_year"] for _, o in results), 3),
          " mean u-swing", round(statistics.mean(o["u_swing"] for _, o in results), 3),
          " mean cpi vol", round(statistics.mean(o["cpi_vol"] or 0 for _, o in results), 4),
          "(month-average", round(statistics.mean(o["cpi_vol_avg"] or 0 for _, o in results), 4), ")",
          " mean real wage", round(statistics.mean(o["facts"]["real_wage"] or 0 for _, o in results), 3),
          " waste", round(statistics.mean(o["waste_gdp"] or 0 for _, o in results), 3),
          " overcapacity", round(statistics.mean(o["overcapacity"] or 0 for _, o in results), 2))


if __name__ == "__main__":
    main()
