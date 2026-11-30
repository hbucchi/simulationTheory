"""Personality: frugal-lavish (leisure spending, diminishing returns on entertainment), set per
agent or for a group; idle savings go into bonds."""
import threading
import unittest

import server
from simulation import World, economy
from simulation.modules.leisure import Leisure
from simulation.rules import GOODS, Rules
from tests.classic import CALM

EMPTY = {g: 0 for g in GOODS}


def world(**rules):
    return World(seed=1, rules=Rules.from_dict({"assets": EMPTY, "starting_banks": 0, "investing_enabled": False,
                                                "gov_policies": [], **rules}))


class AdaptationTests(unittest.TestCase):
    def test_lavish_agents_tire_of_entertainment_frugal_ones_do_not(self):
        w = world()
        lavish = w.create_agent(needs=CALM, money=0, inventory=EMPTY, lavishness=1.0)
        frugal = w.create_agent(needs=CALM, money=0, inventory=EMPTY, lavishness=0.0)
        for a in (lavish, frugal):
            a.recent_fun = {"games": 10}
        self.assertAlmostEqual(economy.adaptation(lavish, "boredom", w.rules, "games"), 1 / (1 + 0.5 * 10))
        self.assertEqual(economy.adaptation(frugal, "boredom", w.rules, "games"), 1.0)
        self.assertEqual(economy.adaptation(lavish, "hunger", w.rules, "games"), 1.0)    # only entertainment
        # Tired of games, not of everything: another good still pleases fully (variety is worth paying for).
        self.assertEqual(economy.adaptation(lavish, "boredom", w.rules, "media"), 1.0)


class LeisureTests(unittest.TestCase):
    def test_a_rich_lavish_agent_spends_on_entertainment_a_frugal_one_does_not(self):
        w = world(trade_radius=5000)
        seller = w.create_agent(needs=CALM, money=0, inventory={**EMPTY, "games": 500})
        lavish = w.create_agent(needs=CALM, money=1e6, inventory=EMPTY, lavishness=1.0)
        frugal = w.create_agent(needs=CALM, money=1e6, inventory=EMPTY, lavishness=0.0)
        w.update_demand()
        prices = {**w.current_prices(), **{g: 10.0 for g in GOODS}}
        w.current_prices = lambda include_labor=True: prices
        Leisure().on_step(lavish, w)
        Leisure().on_step(frugal, w)
        self.assertLess(lavish.money, 1e6)
        self.assertGreater(seller.money, 0)
        self.assertEqual(frugal.money, 1e6)


    def test_income_above_living_costs_is_spent_even_without_savings(self):
        # Keynes's consumption function: a lavish worker with no savings beyond its month's budget still
        # spends out of an income above its living costs; with no such surplus it doesn't.
        w = world(trade_radius=5000)
        w.create_agent(needs=CALM, money=0, inventory={**EMPTY, "games": 500})
        earner = w.create_agent(needs=CALM, money=2000, inventory=EMPTY, lavishness=1.0)
        broke = w.create_agent(needs=CALM, money=2000, inventory=EMPTY, lavishness=1.0)
        w.update_demand()
        prices = {**w.current_prices(), **{g: 10.0 for g in GOODS}}
        w.current_prices = lambda include_labor=True: prices
        w.rules.leisure_rate = 0.0                       # (only the income channel)
        earner.disposable_avg = economy.living_cost(earner, prices, w.rules) + 500
        broke.disposable_avg = 0.0
        for _ in range(5):
            Leisure().on_step(earner, w)
            Leisure().on_step(broke, w)
        self.assertLess(earner.money, 2000)
        self.assertEqual(broke.money, 2000)


class GroupTests(unittest.TestCase):
    def test_players_set_a_trait_for_a_group(self):
        w = World(seed=2, rules=Rules.from_dict({"agents": 20}))
        w.spawn_random_agents()
        sim = server.Simulation.__new__(server.Simulation)
        sim.lock, sim.world, sim.detail = threading.Lock(), w, None
        sim.set_personality({"group": "owners", "trait": "lavishness", "value": 0.9})
        owners = [a for a in w.agents if a.assets]
        self.assertTrue(owners and all(a.personality["lavishness"] == 0.9 for a in owners))
        with self.assertRaises(ValueError):
            sim.set_personality({"group": "martians", "trait": "lavishness", "value": 1})


class SavingsTests(unittest.TestCase):
    def test_idle_money_buys_bonds_and_the_treasury_gets_it(self):
        w = world(bond_issue_mode="fixed", bond_issue_month=50_000)     # the government issues 50,000 this month
        w.government.debt.yearly_gdp = lambda world: 1e9
        saver = w.create_agent(needs=CALM, money=1e6, inventory=EMPTY)
        lent = w.government.debt.sell_to(w, saver, 50_000)
        self.assertAlmostEqual(lent, 50_000)
        self.assertAlmostEqual(w.government.treasury, 50_000)
        self.assertAlmostEqual(w.government.debt.held_by(saver), 50_000)
        self.assertEqual(w.government.debt.sell_to(w, saver, 10_000), 0)       # nothing more on offer this month

    def test_savers_cant_lend_to_a_government_that_isnt_borrowing(self):
        w = world()                                                       # issue mode: cover spending
        w.government.debt.yearly_gdp = lambda world: 1e9
        saver = w.create_agent(needs=CALM, money=1e6, inventory=EMPTY)
        self.assertEqual(w.government.debt.sell_to(w, saver, 50_000), 0)


if __name__ == "__main__":
    unittest.main()
