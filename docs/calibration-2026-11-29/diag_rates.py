"""Do interest rates matter? Settle at 2%, then hold the policy rate at RATE (Taylor rule off) for DAYS days.
Prints investment (capital goods built into plant) / GDP, loans outstanding, CPI, unemployment and
deprivation over the period.
    python diag_rates.py DAYS RATE SEED [SEED ...]"""
import json, multiprocessing as mp, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.rules import Rules


def daily(rate, w):
    return (1 + rate) ** (1 / w.year_steps()) - 1


def run(args):
    seed, days, rate, extra = args
    w = World(seed=seed, rules=Rules.from_dict({"agents": 200, "taylor_enabled": False, **extra}))
    w.government.set("min_rate", daily(0.02, w))
    w.spawn_random_agents()
    w.settle()
    w.government.set("min_rate", daily(rate, w))
    gdp = inv = cons = 0.0
    built0 = sum(w.assets_built.values())
    loans = []
    for d in range(days):
        w.step()
        h = w.recorder.history[-1]
        p = h["prices"]
        gdp += sum((h["produced"][g] - h["used"][g]) * p[g] for g in economy.GOODS)
        inv += sum(h["invested"][g] * p[g] for g in economy.GOODS)
        cons += sum(h["consumed"][g] * p[g] for g in economy.GOODS)
        if d % 30 == 29:
            loans.append(round(sum(l.balance for b in w.banking.banks for l in b.loans)))
    hist = list(w.recorder.history)[-days:]
    return {"seed": seed, "rate": rate, "investment_share": round(inv / gdp, 3), "consumption_share": round(cons / gdp, 3),
            "gdp_day": round(gdp / days), "shares_built": round(sum(w.assets_built.values()) - built0, 1),
            "loans_by_month": loans, "cpi_end": round(hist[-1]["cpi"], 1),
            "unemployment": round(sum(h["lf_unemployment"] for h in hist) / days, 3),
            "deprivation": round(sum(h["in_need_core"] for h in hist) / days, 3),
            "deaths": sum(h["deaths"] for h in hist)}


if __name__ == "__main__":
    days, rate, seeds = int(sys.argv[1]), float(sys.argv[2]), [int(s) for s in sys.argv[3:]]
    extra = json.loads(__import__("os").environ.get("EXTRA", "{}"))
    with mp.Pool(min(4, len(seeds))) as pool:
        for r in pool.map(run, [(s, days, rate, extra) for s in seeds]):
            print(json.dumps(r))
