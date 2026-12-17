from unittest import TestCase
from scripts.rc3.numeric import Policy, compare, F


class Numeric(TestCase):
    def test_precision(self):
        self.assertEqual(
            compare("2.1 kg", "2.09 kg", "quantity"), ("precision_review", None)
        )
        self.assertTrue(compare("2.1 kg", "2100 g", "quantity")[1])
        self.assertFalse(compare("2.1 kg", "2.1 s", "quantity")[1])
        for text in ["2", "2 kg or 3 kg", "1/0 kg", "1e999 kg", None]:
            self.assertIsNone(compare("2 kg", text, "quantity")[1])

    def test_round(self):
        rule = Policy("step", F(1, 10), "fixture")
        for x, ok in [
            ("2050 g", True),
            ("2149 g", True),
            ("2150 g", False),
            ("2049 g", False),
        ]:
            self.assertEqual(compare("2.1 kg", x, "quantity", rule)[1], ok)
        self.assertTrue(compare("-2.1", "-2.05", "real", rule)[1])

    def test_limits(self):
        with self.assertRaises(ValueError):
            Policy("relative", F(1, 10))
        for mode in ("relative", "absolute"):
            rule = Policy(mode, F(1, 100), "fixture")
            self.assertTrue(compare("1", "1.01", "real", rule)[1])
            self.assertFalse(compare("1", "1.011", "real", rule)[1])
        self.assertIsNone(
            compare(
                "0",
                "1",
                "real",
                rule if rule.mode == "relative" else Policy("relative", 1, "fixture"),
            )[1]
        )
