"""Capacity follows demand (idle plant retired) and perishables made to demand: both switchable rules."""
import unittest

from simulation import World
from simulation.rules import Rules


def settled(**rules):
    w = World(seed=5, rules=Rules.from_dict({"agents": 40, **rules}))
    w.spawn_random_agents()
    for _ in range(40):
        w.step()
    return w


class IdleScrapTests(unittest.TestCase):
    def test_idle_plant_wears_out_faster_and_plant_in_use_does_not(self):
        w = settled(idle_scrap_rate=0.5)
        g = "telecom"                                     # far more capacity than anyone buys
        used, flow, cap = w.market_flows[g]
        w.demand_avg[g] = 0.1 * cap                       # a tenth of capacity is wanted
        self.assertGreater(w.idle_scrap_per_step(g), 0.0)
        w.demand_avg[g] = cap                             # fully used: nothing extra wears out
        self.assertEqual(w.idle_scrap_per_step(g), 0.0)

    def test_capital_goods_housing_and_own_use_services_are_left_alone(self):
        w = settled(idle_scrap_rate=0.5)
        for g in ("machinery", "construction", "housing", "banking"):
            w.demand_avg[g] = 0.0
            self.assertEqual(w.idle_scrap_per_step(g), 0.0, g)

    def test_off_by_default(self):
        w = settled()
        w.demand_avg["telecom"] = 0.0
        self.assertEqual(w.idle_scrap_per_step("telecom"), 0.0)


class PerishablesToDemandTests(unittest.TestCase):
    def test_a_perishable_maker_stocks_only_what_its_share_of_demand_clears(self):
        from simulation import economy
        from simulation.world import PERISHABLE_BUFFER
        g = "electricity"                                 # keeps 20 days, capacity well above demand
        results = {}
        for flag in (True, False):
            w = settled(perishables_to_demand=flag, max_output_stock=0)
            maker = next(a for a in w.agents if a.assets.get(g, 0) > 0)
            shares, life = maker.assets[g], w.rules.shelf_life[g]
            by_demand = w.expected_sales(g, shares) * life * PERISHABLE_BUFFER
            by_capacity = w.planned_output(g, shares) * min(w.rules.output_buffer_steps, life * PERISHABLE_BUFFER)
            self.assertLess(by_demand + 2, by_capacity)   # (the case that matters: capacity >> demand)
            stock = int(by_demand + economy.input_target(maker, g, w.rules)) + 1
            have = maker.inventory.count(g)
            if have < stock:
                maker.inventory.add(g, stock - have)
            else:
                maker.inventory.remove(g, have - stock)
            results[flag] = w.usable_jobs(maker, g)
        self.assertEqual(results[True], 0.0)              # enough for what sells: it stops
        self.assertGreater(results[False], 0.0)           # by capacity it would keep making it

if __name__ == "__main__":
    unittest.main()
