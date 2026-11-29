"""The lab: the same economy run with and without a change, on several seeds.

A run settles the economy (rules.settle_days), then plays ``days`` days and summarises them (the
model-health facts plus GDP, deaths and prices). A comparison runs a baseline and variants (rule
overrides) on the same seeds and reports each variant's effect: the mean of (variant - baseline) over
the seeds, with the lowest and highest. ``module_variants`` makes one variant per module switched off,
naming the modules that go off with it (those that need it), and one per module that is off switched on.

Runs are independent, so they go to a process pool (``workers``). Used by scripts/module_impact.py
and the server's /api/lab endpoints.
"""
import multiprocessing as mp
import statistics

from . import economy
from .health import TARGETS, measure
from .rules import MODULES, Rules, apply_module_dependencies

# What a run reports (besides the model-health facts): key -> (label, unit).
EXTRA = {
    "gdp_day": ("GDP a day (value added)", "money"),
    "deaths_count": ("Deaths", "num"),
    "cpi_change": ("Price level change", "pct"),
}
FACTS = {k: (label, unit) for k, (label, unit, *_rest) in TARGETS.items()}


def run_one(rules_dict, seed, days):
    """Settle, play ``days`` days, summarise: {key: value}."""
    from .world import World
    w = World(seed=seed, rules=Rules.from_dict(rules_dict))
    w.spawn_random_agents()
    w.settle()
    start = len(w.recorder.history)
    cpi0 = w.recorder.history[-1]["cpi"] if w.recorder.history else 100.0
    for _ in range(days):
        w.step()
        if not w.agents:
            break
    hist = list(w.recorder.history)[start:]
    values, _ = measure(w, window=min(days, 90)) if w.agents else ({k: None for k in TARGETS}, 0)
    out = dict(values)
    gdp = sum((h["produced"][g] - h["used"][g]) * h["prices"][g] for h in hist for g in economy.GOODS)
    out["gdp_day"] = gdp / max(1, len(hist))
    out["deaths_count"] = sum(h["deaths"] for h in hist)
    out["cpi_change"] = (hist[-1]["cpi"] / cpi0 - 1) if hist and cpi0 else None
    out["alive"] = len(w.agents)
    return out


def _job(args):
    name, rules_dict, seed, days = args
    try:
        return name, seed, run_one(rules_dict, seed, days), None
    except Exception as e:          # (a variant that can't run is reported, not fatal)
        return name, seed, None, f"{type(e).__name__}: {e}"


def module_variants(base=None):
    """{name: overrides}: one variant per module that is on in ``base``, switched off. Each variant
    says which other modules go off with it (they need it)."""
    base = base or {}
    rules = Rules.from_dict(base)
    variants, notes = {}, {}
    for key, (rule, label, needs, about) in MODULES.items():
        if not getattr(rules, rule):
            continue
        trial = Rules.from_dict({**base, rule: False})
        also = [MODULES[k][1] for k, (r, *_x) in MODULES.items()
                if k != key and getattr(rules, r) and not getattr(trial, r)]
        variants[f"without {label}"] = {rule: False}
        notes[f"without {label}"] = also
    # Modules off by default: one variant with each switched on (if what it needs is on).
    for key, (rule, label, needs, about) in MODULES.items():
        if getattr(rules, rule):
            continue
        trial = Rules.from_dict({**base, rule: True})
        if getattr(trial, rule):
            variants[f"with {label}"] = {rule: True}
            notes[f"with {label}"] = []
    return variants, notes


def compare(base, variants, seeds, days, workers=4, progress=None):
    """Run ``base`` (rule overrides) and each variant (more overrides on top of it) on ``seeds``.
    Returns {"baseline": {key: mean}, "variants": {name: {key: {"mean", "low", "high", "base"}}},
    "errors": {...}, "keys": {key: (label, unit)}}. ``progress(done, total)`` is called as runs finish."""
    jobs = [("baseline", dict(base), s, days) for s in seeds]
    for name, over in variants.items():
        jobs += [(name, {**base, **over}, s, days) for s in seeds]
    results, errors = {}, {}
    with mp.Pool(max(1, min(workers, len(jobs)))) as pool:
        for i, (name, seed, out, err) in enumerate(pool.imap_unordered(_job, jobs)):
            if err:
                errors.setdefault(name, []).append(f"seed {seed}: {err}")
            else:
                results.setdefault(name, {})[seed] = out
            if progress:
                progress(i + 1, len(jobs))
    keys = {**FACTS, **EXTRA}
    base_runs = results.get("baseline", {})
    baseline = {k: _mean([r.get(k) for r in base_runs.values()]) for k in keys}
    effects = {}
    for name in variants:
        runs = results.get(name, {})
        row = {}
        for k in keys:
            diffs = [runs[s].get(k) - base_runs[s].get(k) for s in runs
                     if s in base_runs and runs[s].get(k) is not None and base_runs[s].get(k) is not None]
            row[k] = ({"mean": statistics.mean(diffs), "low": min(diffs), "high": max(diffs),
                       "value": _mean([runs[s].get(k) for s in runs])} if diffs else None)
        effects[name] = row
    return {"baseline": baseline, "variants": effects, "errors": errors, "keys": keys,
            "seeds": list(seeds), "days": days}


def _mean(values):
    values = [v for v in values if v is not None]
    return statistics.mean(values) if values else None


def to_markdown(result, notes=None, top=None):
    """A table: one row per variant, its effect on each headline measure (mean, and the range)."""
    keys = ["gdp_day", "unemployment", "deprivation", "real_wage", "labour_share", "investment_share",
            "cpi_change", "top10_wealth", "deaths_count"]
    labels = result["keys"]

    def fmt(k, d):
        if d is None:
            return "—"
        unit = labels[k][1]
        if unit == "pct":
            f = lambda v: f"{v * 100:+.1f}"
            return f"{f(d['mean'])} pts ({f(d['low'])} to {f(d['high'])})"
        if unit == "money":
            base = result["baseline"].get(k) or 1
            return f"{d['mean'] / base * 100:+.0f}% ({d['low'] / base * 100:+.0f} to {d['high'] / base * 100:+.0f})"
        return f"{d['mean']:+.2f} ({d['low']:+.2f} to {d['high']:+.2f})"

    head = "| Change | " + " | ".join(labels[k][0] for k in keys) + " | Also switched off |"
    lines = [head, "|" + "---|" * (len(keys) + 2)]
    b = result["baseline"]
    lines.append("| **Baseline (values)** | " + " | ".join(
        "—" if b.get(k) is None else (f"{b[k] * 100:.1f}%" if labels[k][1] == "pct" else f"{b[k]:,.2f}")
        for k in keys) + " | |")
    for name, row in result["variants"].items():
        also = ", ".join((notes or {}).get(name, [])) or ""
        lines.append(f"| {name} | " + " | ".join(fmt(k, row.get(k)) for k in keys) + f" | {also} |")
    return "\n".join(lines)
