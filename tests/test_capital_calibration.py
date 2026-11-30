"""The cost of capital, asset values, the shutdown rule and how projects are sized (2026-11-29
calibration: capital about three years of output, earning a realistic return)."""
import unittest

from simulation import World
from simulation.modules.build import MIN_PROJECT_SHARES, Build
from simulation.rules import GOODS, Rules, daily_use, demand_sized_shares
from tests.classic import CALM

EMPTY = {g: 0 for g in GOODS}


def world(**rules):
    return World(seed=1, rules=Rules.from_dict({"assets": EMPTY, "starting_banks": 0, "investing_enabled": False,
                                                "gov_policies": [], "demand_pricing_enabled": False,
                                                "tax_production": 0, "tax_profit": 0, **rules}))


class CostOfCapitalTests(unittest.TestCase):
    def test_price_covers_labour_and_the_cost_of_capital(self):
        w = world()
        w.labor.wage = 100.0
        w._dep_prices = w.cost_prices()          # plant valued at yesterday's prices
        prices = w.current_prices()
        labour = 100.0 / w.productivity_now["water"]
        plant = w.build_cost_money("water", w._dep_prices)
        rate = w.depreciation_per_step("water") + w.government.effective_return(w.rules, "water", planned=True)
        self.assertGreater(plant, 0)
        self.assertAlmostEqual(prices["water"], labour + plant * rate / w.asset_output("water", 1.0))

    def test_a_higher_required_return_makes_goods_dearer(self):
        prices = []
        for premium in (0.06, 0.2):
            w = world(required_return_premium=premium)
            w.labor.wage = 100.0
            w._dep_prices = w.cost_prices()
            prices.append(w.current_prices()["water"])
        self.assertGreater(prices[1], prices[0])

    def test_firms_plan_on_a_rate_that_follows_the_policy_rate_slowly(self):
        w = world(cost_of_capital_half_life_days=30)
        gov = w.government
        gov.update_planning_rate(w.rules)
        self.assertEqual(gov.planning_rate, gov.min_rate)         # starts at the actual rate
        gov.set("min_rate", 0.001)
        for _ in range(30):
            gov.update_planning_rate(w.rules)
        self.assertAlmostEqual(gov.planning_rate, 0.0005, places=9)   # half the gap in one half-life
        self.assertGreater(gov.effective_return(w.rules, "water"), gov.effective_return(w.rules, "water", planned=True))
        w.rules.cost_of_capital_half_life_days = 0
        gov.update_planning_rate(w.rules)
        self.assertEqual(gov.planning_rate, 0.001)                # 0 = at once


class AssetValueTests(unittest.TestCase):
    def test_a_wearing_plant_is_worth_its_profit_over_the_required_return_plus_wear(self):
        w = world()
        w.labor.wage = 100.0
        prices = {**w.current_prices(), "water": 1000.0}
        value = w.asset_prices(prices)["water"]
        profit = w.asset_output("water", 1) * w.value_added("water", prices) - w.asset_jobs("water", 1) * 100.0
        rate = w.government.effective_return(w.rules, "water") + w.depreciation_per_step("water")
        self.assertAlmostEqual(value, profit / rate)
        no_wear = world(depreciation={g: 0 for g in GOODS})
        no_wear.labor.wage = 100.0
        self.assertGreater(no_wear.asset_prices(prices)["water"], value)


class ShutdownRuleTests(unittest.TestCase):
    def test_a_glut_never_pushes_the_price_below_variable_cost(self):
        w = world()
        w.labor.wage = 100.0
        w.stock_factor["water"] = w.rules.stock_factor_min         # a huge unsold stock
        price = w.current_prices()["water"]
        self.assertAlmostEqual(price, 100.0 / w.productivity_now["water"])   # labour per unit (no inputs)
        self.assertTrue(w.at_cost_floor["water"])
        # Held at the floor, the inventory factor doesn't sink further (it can still rise).
        owner = w.create_agent(needs=CALM, money=0, assets={"water": 1}, inventory=EMPTY)
        w.update_stock_factors({"water": {owner: 10_000}})
        self.assertEqual(w.stock_factor["water"], w.rules.stock_factor_min)
        off = world(variable_cost_floor=False)
        off.labor.wage = 100.0
        off.stock_factor["water"] = off.rules.stock_factor_min
        self.assertLess(off.current_prices()["water"], price)

    def test_perishables_are_judged_against_what_they_can_keep(self):
        w = world()
        owner = w.create_agent(needs=CALM, money=0, assets={"telecom": 1}, inventory=EMPTY)
        life = w.rules.shelf_life["telecom"]
        flow = w.rules.stock_min_flow_share * w.asset_output("telecom", 1)
        self.assertLess(life * 0.5, w.rules.stock_target_days)
        # Holding half its shelf life of flow is on target: no change.
        w.update_stock_factors({"telecom": {owner: flow * life * 0.5}})
        self.assertAlmostEqual(w.stock_factor["telecom"], 1.0)


class ProduceToDemandTests(unittest.TestCase):
    def test_producers_stock_ahead_by_their_share_of_sales_not_their_capacity(self):
        w = world(produce_to_demand=True)
        owner = w.create_agent(needs=CALM, money=0, labor_capacity=1, assets={"grain": 1}, inventory=EMPTY)
        out = w.asset_output("grain", 1)
        days = w.rules.output_buffer_steps
        w.market_flows = {"grain": (out * 0.1, out * 0.1, out)}       # the market buys a tenth of capacity
        owner.inventory.add("grain", int(out * 0.1 * days) + 1)        # a month of its sales on hand
        self.assertEqual(w.usable_jobs(owner, "grain"), 0.0)
        w.rules.produce_to_demand = False                               # by capacity it would keep going
        self.assertGreater(w.usable_jobs(owner, "grain"), 0.0)

    def test_input_buffers_follow_planned_output_and_perishable_inputs_are_kept_briefly(self):
        from simulation import economy
        w = world(produce_to_demand=True)
        rules = w.rules
        owner = w.create_agent(needs=CALM, money=0, assets={"media": 1}, inventory=EMPTY)
        cap = w.asset_output("media", 1)
        w.market_flows = {"media": (cap * 0.1, cap * 0.1, cap)}
        owner.output_capacity = {"media": cap}
        owner.input_plan = {"media": w.planned_output("media", 1)}
        self.assertAlmostEqual(owner.input_plan["media"], cap * 0.1)
        life = rules.shelf_life["electricity"]                         # 20 days: kept for 10
        days = min(rules.input_buffer_steps, life * economy.INPUT_SHELF_SHARE)
        per = rules.inputs["media"]["electricity"]
        import math
        self.assertEqual(economy.input_target(owner, "electricity", rules), math.ceil(round(cap * 0.1 * per * days, 9)))
        owner.input_plan = {}                                           # no plan: full capacity
        self.assertEqual(economy.input_target(owner, "electricity", rules), math.ceil(round(cap * per * days, 9)))


class InvestmentFunctionTests(unittest.TestCase):
    def test_room_to_build_grows_with_q_and_accrues_daily(self):
        from simulation.modules.build import ENTRY_SHARES, build_room, use_build_room
        w = world(investment_adjustment=6, investment_max_year=0.5)
        owner = w.create_agent(needs=CALM, money=0, assets={"grain": 100}, inventory=EMPTY)
        r = w.rules
        year = w.year_steps()
        dep = r.depreciation["grain"]
        w._step_cache = {}
        low = build_room(w, "grain", 1.0)                        # q = 1: replace wear only
        self.assertAlmostEqual(low, 100 * dep / year * r.month_steps)      # starts with a month's room
        w.build_room.clear()
        w._step_cache = {}
        high = build_room(w, "grain", 1.6)                       # q = 1.6: wear + 0.6 / adjustment
        self.assertAlmostEqual(high, 100 * (dep + 0.6 / r.investment_adjustment) / year * r.month_steps)
        use_build_room(w, "grain", high)
        self.assertAlmostEqual(build_room(w, "grain", 1.6), 0.0)   # used up today
        w.tick += 1
        self.assertAlmostEqual(build_room(w, "grain", 1.6), 100 * (dep + 0.6 / r.investment_adjustment) / year)
        w.tick += 10_000
        self.assertAlmostEqual(build_room(w, "grain", 1.6), high)  # at most a month's
        w._step_cache = {}
        w.build_room.clear()
        self.assertAlmostEqual(build_room(w, "food", 1.0), ENTRY_SHARES * r.depreciation["food"] / year * r.month_steps)
        w.rules.investment_adjustment = 0
        self.assertEqual(build_room(w, "grain", 1.0), float("inf"))


class ProjectSizeTests(unittest.TestCase):
    def test_projects_are_sized_to_the_capital_goods_on_offer(self):
        w = world(investing_enabled=True)
        seller = w.create_agent(needs=CALM, money=0, inventory={**EMPTY, "machinery": 10, "construction": 10})
        builder = w.create_agent(needs=CALM, money=0, inventory=EMPTY)
        w.spare_table = {"machinery": {seller: 10}, "construction": {seller: 5}}
        need = w.rules.build_cost["grain"]           # machinery 20, construction 10 per share
        expected = min(10 / need["machinery"], 5 / need["construction"])
        self.assertAlmostEqual(Build.available_shares("grain", w, builder), expected)
        self.assertTrue(Build.available("grain", w, builder))
        w.spare_table = {"machinery": {seller: 0.5}, "construction": {seller: 5}}
        self.assertFalse(Build.available("grain", w, builder))      # not even the smallest project
        self.assertLess(Build.available_shares("grain", w, builder), MIN_PROJECT_SHARES)

    def test_capital_goods_built_into_plant_are_recorded_as_investment(self):
        w = world(investing_enabled=True)
        a = w.create_agent(needs=CALM, money=0, inventory={**EMPTY, "machinery": 2, "construction": 1})
        a.project = {"good": "grain", "shares": 0.1, "need": {"machinery": 2, "construction": 1},
                     "started": 0, "q": 2.0, "borrowed": 0.0}
        Build().progress(a, w)
        self.assertAlmostEqual(a.assets["grain"], 0.1)
        self.assertEqual(a.flow["invested"], {"machinery": 2, "construction": 1})
        self.assertEqual(a.flow["used"], {})                         # not intermediate inputs


class HarmfulReliefTests(unittest.TestCase):
    """A sick, thirsty agent won't drink spirits (they harm its health more than they relieve its
    thirst), so it must not buy them for its thirst or count the bottles it holds as water."""

    def test_a_sick_agent_buys_water_not_spirits(self):
        from simulation import economy
        w = world()
        rules = w.rules
        a = w.create_agent(needs={**CALM, "thirst": 0.9, "health": 0.8}, money=1e5, inventory={**EMPTY, "spirits": 13})
        self.assertFalse(economy.helps(a, "spirits", "thirst", rules))
        self.assertTrue(economy.helps(a, "water", "thirst", rules))
        self.assertEqual(economy.held_relief(a, "thirst", rules), 0.0)       # the bottles don't count
        self.assertEqual(economy.demand(a, "spirits", rules), 0)
        self.assertGreater(economy.demand(a, "water", rules), 0)
        wanted = economy.wanted_goods(a, rules)
        self.assertIn("water", wanted)
        self.assertNotIn("spirits", wanted)
        self.assertEqual(economy.consume(a, rules), {})                     # (and it doesn't drink them)
        # Healthy, the same spirits relieve thirst and count.
        a.health = 0.0
        self.assertTrue(economy.helps(a, "spirits", "thirst", rules))
        self.assertGreater(economy.held_relief(a, "thirst", rules), 0.0)


class SizingTests(unittest.TestCase):
    def test_capital_industries_are_sized_to_replace_worn_plant(self):
        rules = Rules.from_dict({"housing_enabled": False})
        shares = demand_sized_shares(rules)
        year = 12 * rules.month_steps
        need = {k: 0.0 for k in ("machinery", "construction")}
        for g, held in shares.items():
            for k, per in rules.build_cost.get(g, {}).items():
                if k in need:
                    need[k] += held * rules.depreciation[g] / year * per
        for k, units in need.items():
            made = shares[k] * rules.asset_labor[k] * rules.productivity[k]
            self.assertGreaterEqual(made, units * 1.99, k)          # SIZING_HEADROOM x replacement
        self.assertNotEqual(daily_use(rules, extra={"machinery": 1})["steel"], daily_use(rules)["steel"])


if __name__ == "__main__":
    unittest.main()
