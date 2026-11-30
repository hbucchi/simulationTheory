"""Where does GDP go? Value added = consumption + investment + stock built up + goods thrown away.
Per good over days FROM..TO: units produced, used as inputs, consumed, invested, expired, and the
change in what everyone holds (all at the last day's prices).
    python diag_gap.py SEED FROM TO"""
import json, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World
from simulation.rules import Rules

seed, start, end = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
w.spawn_random_agents()
held = lambda: {g: sum(a.inventory.count(g) for a in w.agents) for g in w.rules.active_goods}
for d in range(1, end + 1):
    w.step()
    if d == start:
        before = held()
hist = list(w.recorder.history)[-(end - start):]
after = held()
p = hist[-1]["prices"]
rows, tot = [], {"va": 0, "consumed": 0, "invested": 0, "expired": 0, "stock_change": 0}
for g in w.rules.active_goods:
    s = lambda k: sum(h.get(k, {}).get(g, 0) for h in hist)
    made, used, cons, inv, exp = s("produced"), s("used"), s("consumed"), s("invested"), s("expired")
    dstock = after[g] - before[g]
    resid = made - used - cons - inv - exp - dstock      # should be ~0 (deaths, subsistence, public goods...)
    row = {"g": g, "made": round(made), "used": round(used), "consumed": round(cons), "invested": round(inv),
           "expired": round(exp), "stock_change": dstock, "residual": round(resid), "price": round(p[g])}
    rows.append(row)
    tot["va"] += (made - used) * p[g]
    tot["consumed"] += cons * p[g]
    tot["invested"] += inv * p[g]
    tot["expired"] += exp * p[g]
    tot["stock_change"] += dstock * p[g]
print(json.dumps({k: round(v) for k, v in tot.items()}))
print(json.dumps({k: round(v / tot["va"], 3) for k, v in tot.items() if k != "va"}))
for r in sorted(rows, key=lambda r: -(abs(r["expired"]) + abs(r["stock_change"])) * r["price"])[:14]:
    print(json.dumps(r))
