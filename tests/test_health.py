"""Model health: stylized facts measured from the game's own national accounts and graded."""
import unittest

from simulation import World, economy
from simulation.health import TARGETS, grade, measure, model_health
from simulation.rules import Rules


class GradeTests(unittest.TestCase):
    def test_green_amber_red(self):
        self.assertEqual(grade(0.6, (0.5, 0.7), (0.4, 0.8)), "green")
        self.assertEqual(grade(0.45, (0.5, 0.7), (0.4, 0.8)), "amber")
        self.assertEqual(grade(0.95, (0.5, 0.7), (0.4, 0.8)), "red")
        self.assertIsNone(grade(None, (0.5, 0.7), (0.4, 0.8)))

    def test_every_target_has_ranges_that_nest(self):
        for key, (label, unit, green, amber, why) in TARGETS.items():
            self.assertLessEqual(amber[0], green[0], key)
            self.assertGreaterEqual(amber[1], green[1], key)
            self.assertTrue(why, key)


class MeasureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = World(seed=4, rules=Rules.from_dict({"agents": 40}))
        cls.w.spawn_random_agents()
        for _ in range(45):
            cls.w.step()

    def test_not_ready_before_a_month(self):
        w = World(seed=4, rules=Rules.from_dict({"agents": 10}))
        w.spawn_random_agents()
        for _ in range(5):
            w.step()
        h = model_health(w)
        self.assertFalse(h["ready"])
        self.assertTrue(all(r["value"] is None for r in h["rows"]))

    def test_labour_share_is_gross_pay_over_value_added(self):
        values, days = measure(self.w, window=30)
        hist = list(self.w.recorder.history)[-30:]
        gdp = sum((h["produced"][g] - h["used"][g]) * h["prices"][g] for h in hist for g in economy.GOODS)
        pay = sum(h["compensation"] for h in hist)
        self.assertEqual(days, 30)
        self.assertGreater(pay, 0)
        self.assertAlmostEqual(values["labour_share"], pay / gdp)
        # Gross pay is at least what workers received after salary tax.
        net = sum(h["income_sources"].get("wages", 0) + h["income_sources"].get("government", 0) for h in hist)
        self.assertGreaterEqual(pay + 1e-6, net)

    def test_the_game_state_carries_the_health_page(self):
        h = self.w.to_dict()["health"]
        self.assertTrue(h["ready"])
        self.assertEqual({r["key"] for r in h["rows"]}, set(TARGETS))
        self.assertEqual(sum(h["counts"].values()), sum(1 for r in h["rows"] if r["grade"]))


if __name__ == "__main__":
    unittest.main()
