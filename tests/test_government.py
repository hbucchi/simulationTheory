import unittest

from simulation import World
from simulation.rules import GOODS, Rules
from tests.classic import CALM, CLASSIC

NO_ASSETS = {g: 0 for g in GOODS}
FIXED = {"price_mode": "fixed", "demand_pricing_enabled": False,
         "fixed_prices": {"food": 1, "water": 1, "games": 1, "labor": 2}}


def world_with(**rules):
    return World(seed=1, rules=Rules.from_dict({**CLASSIC, "assets": NO_ASSETS, "investing_enabled": False, **rules}))


class MinimumRateTests(unittest.TestCase):
    def test_rate_is_a_floor_under_asset_returns(self):
        world = world_with(asset_labor={"food": 1}, asset_return={"food": 0.01, "water": 0.05, "games": 0.01}, **FIXED)
        self.assertAlmostEqual(world.asset_prices()["food"], 100)     # 1 unit/step x 1 / 1%
        world.government.min_rate = 0.02
        self.assertAlmostEqual(world.asset_prices()["food"], 50)      # valued at 2% now
        self.assertAlmostEqual(world.government.effective_return(world.rules, "water"), 0.05)  # already above

    def test_rate_comes_from_the_rules(self):
        world = world_with(gov_min_rate=0.03)
        self.assertEqual(world.government.min_rate, 0.03)


class LabourPurchaseTests(unittest.TestCase):
    def test_hires_spare_capacity_with_new_money(self):
        world = world_with(gov_labor_purchase=3, **FIXED)
        workers = [world.create_agent(needs=CALM, money=0, labor_capacity=2) for _ in range(3)]
        world.labor.clear(world)
        self.assertAlmostEqual(world.government.labor_bought, 3)
        self.assertAlmostEqual(sum(w.money for w in workers), world.government.money_created)
        self.assertGreater(world.government.money_created, 0)

    def test_hires_only_what_is_on_offer(self):
        world = world_with(gov_labor_purchase=10, **FIXED)
        world.create_agent(needs=CALM, money=0, labor_capacity=1)
        world.labor.clear(world)
        self.assertLessEqual(world.government.labor_bought, 1)

    def test_injection_grows_the_money_supply(self):
        # No assets: no employers, so the government hires spare capacity every step.
        world = World(seed=2, rules=Rules.from_dict({"agents": 10, "gov_labor_purchase": 1, "money_financing": True,
                                                     "assets": NO_ASSETS}))
        world.spawn_random_agents()
        start = world.base_money()          # (cash + companies' working capital)
        for _ in range(100):
            world.step()
        self.assertGreater(world.government.money_created, 0)
        if len(world.agents) == 10:
            # Base money: agents' cash plus the cash banks hold (deposits and loans only move it).
            base = world.base_money()
            self.assertAlmostEqual(base, start + world.money_issued(), places=6)   # (incl. central bank loans)

    def test_without_money_financing_public_works_need_cash(self):
        world = world_with(gov_labor_purchase=3, money_financing=False, gov_bonds_enabled=False, **FIXED)
        [world.create_agent(needs=CALM, money=0, labor_capacity=2) for _ in range(3)]
        world.labor.clear(world)
        self.assertEqual(world.government.labor_bought, 0)          # an empty treasury hires nobody
        self.assertEqual(world.government.money_created, 0)
        world.government.treasury = 4.0                            # cash for a little labour
        world.labor.clear(world)
        self.assertGreater(world.government.labor_bought, 0)
        self.assertLess(world.government.labor_bought, 3)          # only what 4.0 of cash pays for
        self.assertAlmostEqual(world.government.treasury, 0, places=6)
        self.assertEqual(world.government.money_created, 0)

    def test_no_money_is_printed_by_default(self):
        # Default policy: taxes pay for benefits and public works (balanced budget), no new money.
        world = World(seed=2, rules=Rules.from_dict({"agents": 5}))
        world.spawn_random_agents()
        for _ in range(20):
            world.step()
        self.assertEqual(world.government.money_created, 0)
        self.assertGreater(sum(world.government.revenue.values()), 0)

    def test_deaths_and_deprivation_cost_approval(self):
        from simulation.government import APPROVAL_DEATHS_HALF
        world = World(seed=2, rules=Rules.from_dict({"agents": 10}))
        world.spawn_random_agents()
        for _ in range(5):
            world.step()
        gov = world.government
        last = world.recorder.history[-1]
        last.update(in_need_core=0.0, deaths=0)
        gov.update_approval(world)
        calm = dict(gov.approval_breakdown)
        self.assertEqual(calm["lives"], 1.0)
        # A famine month: half the people in serious need, 2 deaths per 1,000 people.
        last["in_need_core"] = 0.5
        last["deaths"] = round(APPROVAL_DEATHS_HALF * last["population"] / 1000, 9)
        gov.approval = 0.0
        gov.update_approval(world)
        hit = gov.approval_breakdown
        self.assertAlmostEqual(hit["safety"], 0.5)
        self.assertAlmostEqual(hit["lives"], 0.75)       # half the lives score: a quarter off approval
        world2 = World(seed=2, rules=Rules.from_dict({"agents": 10}))   # (target before and after)
        from simulation.government import APPROVAL_WEIGHTS
        before = sum(APPROVAL_WEIGHTS[k] * calm[k] for k in APPROVAL_WEIGHTS)
        after = sum(APPROVAL_WEIGHTS[k] * hit[k] for k in APPROVAL_WEIGHTS) * hit["lives"]
        self.assertLess(after, before * 0.75)

    def test_approval_rate_and_monthly_budget_breakdown(self):
        world = World(seed=2, rules=Rules.from_dict({"agents": 10}))
        world.spawn_random_agents()
        for _ in range(15):
            world.step()
        gov = world.to_dict()["government"]
        self.assertGreaterEqual(gov["approval"], 0.0)
        self.assertLessEqual(gov["approval"], 1.0)
        for key in ("wellbeing", "employment", "safety", "inflation", "taxes", "lives"):
            self.assertIn(key, gov["approval_breakdown"])
        self.assertAlmostEqual(sum(gov["approval_weights"].values()), 1.0)
        bm = gov["budget_month"]
        self.assertIn("inflows", bm)
        self.assertIn("outflows", bm)
        self.assertAlmostEqual(bm["net"], bm["inflows"]["total"] - bm["outflows"]["total"], places=2)


if __name__ == "__main__":
    unittest.main()
