"""Which part of producing to demand breaks the economy? Monthly jobs, deprivation, deaths and waste.
    python diag_variants.py VARIANT SEED DAYS
Variants:
  base        stock ahead by capacity (produce_to_demand off), perishable inputs kept briefly
  ptd_full    produce to demand: output and input buffers follow the market's sales
  ptd_prod    output buffer follows sales, input buffers by capacity
  ptd_perish  both follow sales only for goods that expire; durable goods by capacity
"""
import json, math, sys
sys.path.insert(0, "/home/user/simulationTheory")
from simulation import World, economy
from simulation.rules import Rules
from simulation.world import World as W

variant, seed, days = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rules = {"agents": 200, "produce_to_demand": variant != "base"}
if variant == "ptd_prod":
    original = economy.input_target
    def input_target(agent, resource, rules=economy.DEFAULT_RULES):
        plan, agent.input_plan = agent.input_plan, {}
        try:
            return original(agent, resource, rules)
        finally:
            agent.input_plan = plan
    economy.input_target = input_target
if variant == "ptd_perish":
    planned = W.planned_output
    def planned_output(self, good, shares):
        if not (self.rules.expiry_enabled and self.rules.shelf_life.get(good, 0)):
            return self.asset_output(good, shares)
        return planned(self, good, shares)
    W.planned_output = planned_output
w = World(seed=seed, rules=Rules.from_dict(rules))
w.spawn_random_agents()
acc = {"va": 0.0, "waste": 0.0, "labour": 0.0}
for d in range(1, days + 1):
    w.step()
    h = w.recorder.history[-1]
    p = h["prices"]
    acc["va"] += sum((h["produced"][g] - h["used"][g]) * p[g] for g in h["produced"])
    acc["waste"] += sum(h["expired"][g] * p[g] for g in h["expired"])
    L = w.labor.stats
    acc["labour"] += L["own_use"] + L["hired"] + L["gov_hired"]
    if d % 30 == 0:
        print(json.dumps({"variant": variant, "day": d, "labour_used": round(acc["labour"] / 30, 1),
                          "waste_share": round(acc["waste"] / acc["va"], 3) if acc["va"] > 0 else None,
                          "in_need_core": h["in_need_core"], "unemployment": round(h["lf_unemployment"], 3),
                          "real_wage": round(h["real_wage_days"], 2), "cpi": round(h["cpi"], 1),
                          "deaths": sum(s["deaths"] for s in w.recorder.history)}), flush=True)
        acc = {"va": 0.0, "waste": 0.0, "labour": 0.0}
