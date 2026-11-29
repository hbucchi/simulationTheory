"""Policy game harness: two teams run their own copy of the same economy, deciding month by month.

    python game.py init SEED              # common start: 200 agents, first 30 days (price discovery) played
    python game.py play TEAM 'JSON'       # apply this month's decisions, play 30 days, report

Decisions (all optional), applied with the same functions the game's UI uses (server.py):
    {"policy": {...government / central bank settings (POLICY_LIMITS)...},
     "rate_year": 0.05,                    # convenience: policy rate a year (switches the Taylor rule off)
     "banking": {...set_banking keys...},
     "market": {...set_market keys...},
     "policies": [{"action": "add", "policy": {...}}, {"action": "remove", "id": 1}, ...],
     "note": "why the team did it"}
State: state_<TEAM>.pkl; log: log_<TEAM>.json (one entry per month).
"""
import json, pickle, sys, threading
sys.path.insert(0, "/home/user/simulationTheory")
import server
from simulation import World
from simulation.rules import Rules
from simulation.explain import explain


def sim_for(world):
    sim = server.Simulation.__new__(server.Simulation)
    sim.lock, sim.world, sim.detail = threading.Lock(), world, None
    return sim


def month_report(world, start_tick, start_built, flows):
    h = world.recorder.history[-1]
    g, b = world.government, world.banking.to_dict(world)
    days = world.tick - start_tick
    hist = list(world.recorder.history)[-days:]
    deaths = sum(s["deaths"] for s in hist)
    lb = h["labour_breakdown"]
    sus = g.debt.sustainability(world)
    return {
        "day": world.tick, "month": world.tick // world.rules.month_steps,
        "alive": len(world.agents), "deaths_this_month": deaths,
        "output_value_month": round(flows["output"]), "real_output_month": round(flows["output"] / (h["cpi"] / 100)) if h["cpi"] else None,
        "cpi": round(h["cpi"], 1), "inflation_3m_year": None if h["inflation_annualised"] is None else round(h["inflation_annualised"], 3),
        "inflation_since_base": round(h["inflation"], 3),
        "policy_rate_year": round((1 + g.min_rate) ** world.year_steps() - 1, 4), "taylor_on": g.taylor_enabled,
        "expected_inflation": round(world.expected_inflation, 3),
        "unemployment_ilo": round(h["lf_unemployment"], 3), "participation": round(h["lf_participation"], 3),
        "labour_force": h["lf"], "wage": round(world.labor.wage, 2), "real_wage_days": round(h["real_wage_days"], 2),
        "labour_lost_share": round(lb["lost"] / lb["full_capacity"], 3) if lb.get("full_capacity") else None,
        "labour_share_income": round(flows["wages"] / flows["income"], 3) if flows["income"] else None,
        "in_need_core": round(h["in_need_core"], 3), "need_wellbeing": round(h["need_wellbeing"], 3),
        "gini_wealth": round(h["gini_wealth"], 3), "top10_wealth": round(h["top10_wealth"], 3),
        "approval": round(g.approval, 3), "approval_parts": g.approval_breakdown,
        "treasury": round(g.treasury), "debt": round(g.debt.total), "bond_rate_year": round(g.debt.rate_year(world), 4),
        "debt_r_minus_g": None if sus.get("r_minus_g") is None else round(sus["r_minus_g"], 3),
        "tax_month": round(sum(g.revenue_days[-world.rules.month_steps:])),
        "spent_month": {k: round(v) for k, v in flows["spent"].items() if v},
        "unfunded": {k: round(v, 2) for k, v in g.unfunded.items()},
        "bank_loans": b["loans"], "deposits": b["deposits"], "banks_open": b["open"],
        "capacity_built_month": round(sum(getattr(world, "assets_built", {}).values()) - start_built, 1),
        "owners": h["owners"], "smes": h["smes"],
    }


def play(team, decisions):
    with open(f"state_{team}.pkl", "rb") as f:
        world = pickle.load(f)
    sim = sim_for(world)
    applied = {}
    if "rate_year" in decisions:
        r = float(decisions["rate_year"])
        decisions.setdefault("policy", {}).update({"taylor_enabled": False, "min_rate": (1 + r) ** (1 / world.year_steps()) - 1})
    if decisions.get("policy"):
        sim.set_policy(server.parse_policy(decisions["policy"]))
        applied["policy"] = decisions["policy"]
    if decisions.get("banking"):
        sim.set_banking(decisions["banking"])
        applied["banking"] = decisions["banking"]
    if decisions.get("market"):
        sim.set_market(decisions["market"])
        applied["market"] = decisions["market"]
    for change in decisions.get("policies", []):
        sim.change_policies(change)
    applied["policies"] = decisions.get("policies", [])
    start_tick, start_built = world.tick, sum(getattr(world, "assets_built", {}).values())
    flows = {"output": 0.0, "wages": 0.0, "income": 0.0, "spent": {}}
    for _ in range(world.rules.month_steps):
        world.step()
        h = world.recorder.history[-1]
        flows["output"] += h["output_value"]
        flows["wages"] += h["income_sources"].get("wages", 0.0)
        flows["income"] += h["income"]
        for k, v in world.government.step_spent.items():
            flows["spent"][k] = flows["spent"].get(k, 0.0) + v
    report = month_report(world, start_tick, start_built, flows)
    report["decisions"] = applied
    report["note"] = decisions.get("note", "")
    report["policies_now"] = [{"id": p.id, "name": p.name, "kind": p.kind, "audience": p.audience, "budget": p.budget,
                               "funded": round(p.funded, 2)} for p in world.government.policies.items]
    report["why_labour"] = explain(world, "labour")["summary"]
    with open(f"state_{team}.pkl", "wb") as f:
        pickle.dump(world, f)
    log = json.load(open(f"log_{team}.json")) if __import__("os").path.exists(f"log_{team}.json") else []
    log.append(report)
    json.dump(log, open(f"log_{team}.json", "w"), indent=1)
    return report


if __name__ == "__main__":
    if sys.argv[1] == "init":
        seed = int(sys.argv[2])
        w = World(seed=seed, rules=Rules.from_dict({"agents": 200}))
        w.spawn_random_agents()
        for _ in range(w.rules.cpi_warmup_days):
            w.step()
        for team in ("A", "B"):
            with open(f"state_{team}.pkl", "wb") as f:
                pickle.dump(w, f)
            json.dump([], open(f"log_{team}.json", "w"))
        print(json.dumps({"day": w.tick, "inherited": month_report(w, 0, 0, {"output": 0, "wages": 0, "income": 0, "spent": {}})}, indent=1))
    else:
        print(json.dumps(play(sys.argv[2], json.loads(sys.argv[3])), indent=1))
