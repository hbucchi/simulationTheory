"""Fiscal levers players asked for (policy game G-07): wage subsidy, investment tax credit, a minimum
income guarantee and public investment in infrastructure."""
import unittest

from simulation import World, economy
from simulation.labor import LaborMarket
from simulation.modules.build import ranked_builds, refund_credit
from simulation.rules import GOODS, Rules
from tests.classic import CALM

EMPTY = {g: 0 for g in GOODS}


def world(**rules):
    return World(seed=1, rules=Rules.from_dict({"assets": EMPTY, "starting_banks": 0, "investing_enabled": False,
                                                "gov_policies": [], "tax_wage": 0, **rules}))


class WageSubsidyTests(unittest.TestCase):
    def test_the_treasury_pays_a_share_of_todays_wages(self):
        w = world(gov_wage_subsidy=0.25)
        firm = w.create_agent(needs=CALM, money=0, inventory=EMPTY)
        firm.flow["wages_worked"] = 400.0
        w.government.treasury = 1000
        stats = {}
        LaborMarket._wage_subsidy(w, stats)
        self.assertAlmostEqual(firm.money, 100)
        self.assertAlmostEqual(w.government.treasury, 900)
        self.assertAlmostEqual(w.government.step_spent["subsidies"], 100)
        self.assertAlmostEqual(stats["wage_subsidy"], 100)

    def test_a_short_treasury_pays_pro_rata(self):
        w = world(gov_wage_subsidy=0.5, gov_bonds_enabled=False)
        a, b = (w.create_agent(needs=CALM, money=0, inventory=EMPTY) for _ in range(2))
        a.flow["wages_worked"], b.flow["wages_worked"] = 100.0, 300.0
        w.government.treasury = 100
        LaborMarket._wage_subsidy(w, {})
        self.assertAlmostEqual((a.money, b.money), (25, 75))


class InvestmentCreditTests(unittest.TestCase):
    def test_q_is_on_the_cost_after_the_credit_and_the_credit_is_refunded(self):
        w = world(gov_investment_credit=0.2)
        prices = w.current_prices()
        values = {g: 1e9 for g in GOODS}                 # (worth building: q above 1)
        cost = w.build_cost_money("grain", prices)
        w._step_cache = {}
        q = dict((g, q) for g, q, _ in ranked_builds(w, prices, values))
        self.assertAlmostEqual(q["grain"], 1e9 / (cost * 0.8))
        a = w.create_agent(needs=CALM, money=0, inventory=EMPTY)
        w.government.treasury = 1e6
        self.assertAlmostEqual(refund_credit(w, a, 500.0), 100.0)
        self.assertAlmostEqual(a.money, 100.0)
        self.assertAlmostEqual(refund_credit(w, a, 500.0, company=True), 100.0)
        self.assertAlmostEqual(a.company_cash, 100.0)
        off = world()
        self.assertEqual(refund_credit(off, off.create_agent(needs=CALM, money=0, inventory=EMPTY), 500.0), 0.0)


class IncomeFloorTests(unittest.TestCase):
    def test_everyone_is_topped_up_to_the_floor(self):
        w = world(gov_income_floor_days=10)
        prices = w.current_prices(include_labor=False)
        poor = w.create_agent(needs=CALM, money=0, inventory=EMPTY)
        rich = w.create_agent(needs=CALM, money=1e9, inventory=EMPTY)
        floor = 10 * economy.living_cost(poor, prices, w.rules)
        self.assertGreater(floor, 0)
        w.government.treasury = 1e9
        stats = {}
        LaborMarket._income_floor(w, prices, stats)
        self.assertAlmostEqual(poor.money, floor)
        self.assertEqual(rich.money, 1e9)
        self.assertEqual(stats["income_floor_people"], 1)


class InfrastructureTests(unittest.TestCase):
    def test_public_works_build_infrastructure_that_raises_productivity(self):
        w = world(public_works_output="infrastructure", infrastructure_scale=1.0, infrastructure_depreciation=0)
        worker = w.create_agent(needs=CALM, money=0, inventory=EMPTY)
        worker.asking_wage = 10
        w.government.treasury = 1e6
        before = dict(w.productivity_now)
        hired = LaborMarket._public_works(w, [worker], {worker: 1.0}, 1.0, {})
        self.assertAlmostEqual(w.infrastructure, hired)
        w.update_infrastructure()
        boost = (1 + hired / (1 * 1.0)) ** w.rules.infrastructure_elasticity
        self.assertAlmostEqual(w.infra_factor, boost)
        for g in ("grain", "food"):
            self.assertAlmostEqual(w.productivity_now[g], before[g] * boost)

    def test_infrastructure_wears_out(self):
        w = world(infrastructure_depreciation=0.5)
        w.create_agent(needs=CALM, money=0, inventory=EMPTY)
        w.infrastructure = 100.0
        for _ in range(w.year_steps()):
            w.update_infrastructure()
        self.assertAlmostEqual(w.infrastructure, 50.0, places=6)


if __name__ == "__main__":
    unittest.main()
