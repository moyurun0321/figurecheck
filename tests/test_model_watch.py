import unittest
from scripts.model_watch import candidate, catalog


class ModelWatchTest(unittest.TestCase):
    def test_select_safe_stable_successor(self):
        names = ["gpt-6.9-sol", "gpt-6.10-sol", "gpt-7-astra", "gpt-7-sol-preview",
                 "gpt-7-sol-2026-12-01"]
        models = catalog("\n".join(f"- [Model](/api/docs/models/{name}.md)" for name in names))
        self.assertEqual(models, set(names[:3]))
        self.assertEqual(candidate("gpt-6.9-sol", models), "gpt-6.10-sol")
        self.assertIsNone(candidate("gpt-6.10-sol", models))
        with self.assertRaises(ValueError):
            candidate("gpt-6-sol", models)
