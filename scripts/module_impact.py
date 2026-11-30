"""What does each module do? Run the default economy (settled start) and the same economy with each module
switched off, on several seeds, and print a markdown table of each module's effect (mean and range).

    python scripts/module_impact.py [DAYS] [SEEDS...] [--agents N] [--out FILE]

Defaults: 180 days, seeds 11 12 13, 200 agents. Every run settles first (setup: settled start).
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from simulation.lab import compare, module_variants, to_markdown

if __name__ == "__main__":
    args = sys.argv[1:]
    agents, out = 200, None
    if "--agents" in args:
        i = args.index("--agents"); agents = int(args[i + 1]); del args[i:i + 2]
    if "--out" in args:
        i = args.index("--out"); out = args[i + 1]; del args[i:i + 2]
    days = int(args[0]) if args else 180
    seeds = [int(s) for s in args[1:]] or [11, 12, 13]
    base = {"agents": agents}
    variants, notes = module_variants(base)
    t0 = time.time()
    result = compare(base, variants, seeds, days, workers=os.cpu_count() or 4,
                     progress=lambda d, n: print(f"\r{d}/{n} runs", end="", file=sys.stderr, flush=True))
    print(file=sys.stderr)
    table = to_markdown(result, notes)
    text = (f"Module impact: {agents} agents, settled start, then {days} days; seeds {', '.join(map(str, seeds))}. "
            f"Each cell: the change vs the baseline (mean, and the lowest to highest over the seeds). "
            f"({time.time() - t0:.0f} s)\n\n" + table + "\n")
    if result["errors"]:
        text += "\nErrors: " + "; ".join(f"{k}: {v}" for k, v in result["errors"].items()) + "\n"
    print(text)
    if out:
        open(out, "w").write(text)
