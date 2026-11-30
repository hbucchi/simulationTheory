"""The lab: the same economy with and without a module, on several seeds."""
import unittest

from simulation.lab import compare, module_variants, to_markdown
from simulation.rules import Rules


class LabTests(unittest.TestCase):
    def test_one_variant_per_module_naming_what_goes_off_with_it(self):
        variants, notes = module_variants({})
        rules = Rules()
        self.assertIn("without Commercial banks", variants)
        self.assertEqual(variants["without Commercial banks"], {"banking_enabled": False})
        self.assertIn("Consumer credit", notes["without Commercial banks"])     # it needs banks
        self.assertEqual(notes["without Selling surplus"], [])
        if not rules.expectations_enabled:
            self.assertEqual(variants["with Inflation expectations"], {"expectations_enabled": True})

    def test_compare_reports_each_variant_against_the_same_seeds(self):
        base = {"agents": 15, "settle_days": 10}
        result = compare(base, {"without Government & central bank": {"government_enabled": False}}, [1, 2], 10, workers=2)
        self.assertEqual(result["errors"], {})
        row = result["variants"]["without Government & central bank"]
        d = row["gdp_day"]
        self.assertLessEqual(d["low"], d["mean"])
        self.assertLessEqual(d["mean"], d["high"])
        self.assertIsNotNone(result["baseline"]["gdp_day"])
        self.assertIn("without Government", to_markdown(result))


if __name__ == "__main__":
    unittest.main()
