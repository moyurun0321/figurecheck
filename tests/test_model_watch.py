import unittest
from scripts.model_watch import candidate, prices, TIERS


class ModelWatchTest(unittest.TestCase):
    def test_select_safe_stable_successor(self):
        rows = {"gpt-6.9-sol": 2, "gpt-6.10-sol": 2, "gpt-6.11-sol": 3,
                "gpt-7-astra": 1, "gpt-7-sol-preview": 1}
        rates = prices("\n".join("### " + tier + " pricing data\n" + "\n".join(
            "| " + name + " |" + (" $" + str(cost) + " |") * 10 for name, cost in rows.items())
            for tier in TIERS))
        self.assertEqual(candidate("gpt-6.9-sol", rates), "gpt-6.10-sol")
        del rates["gpt-6.10-sol"]["Fast"]
        self.assertIsNone(candidate("gpt-6.9-sol", rates))
        with self.assertRaises(ValueError):
            candidate("gpt-6.10-sol", rates)
