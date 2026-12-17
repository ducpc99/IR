from scripts.rc2.grading import evaluate, math_gold, kind_of
from unittest import TestCase


class NewGrades(TestCase):
    def test_real(self):
        for x, y in [
            (r"\sqrt{8}", r"2\sqrt{2}"),
            ("1.2e-3", "0.0012"),
            ("-1/2", r"-\frac{1}{2}"),
            ("3.0", "3"),
        ]:
            self.assertEqual(evaluate(x, y, "real"), ("ok", True))
        self.assertFalse(evaluate("-3", "3", "real")[1])

    def test_units(self):
        for x, y in [("1 m", "100 cm"), ("36 km/h", "10 m/s"), ("1000 mg", "1 g")]:
            self.assertTrue(evaluate(x, y, "quantity")[1])
        self.assertFalse(evaluate("1 m", "1 s", "quantity")[1])
        self.assertIsNone(evaluate("1 m", "1", "quantity")[1])

    def test_safety(self):
        for x in [
            "1*",
            "*1",
            "1/0",
            "1e999",
            "1 or 3",
            "1;1",
            "1.2e-4 kg",
            "\\sqrt{-1}",
            "",
            None,
        ]:
            self.assertIsNone(evaluate("1", x, "real")[1])
        self.assertEqual(evaluate("1/0", "1", "real")[0], "invalid_gold")
        self.assertEqual(evaluate("proof", "proof", "rubric")[0], "unsupported")

    def test_names(self):
        self.assertIsNone(evaluate("CO", "Co", "term")[1])
        self.assertIsNone(evaluate("AA", "Aa", "term")[1])
        self.assertTrue(evaluate("word", "alt", "term", ("alt",))[1])

    def test_set_poly(self):
        self.assertTrue(evaluate(r"\{1,2\}", r"\{2,1\}", "set")[1])
        self.assertFalse(evaluate(r"\{1,2\}", r"\{2,3\}", "set")[1])
        self.assertTrue(evaluate("x^2-1", "(x-1)*(x+1)", "polynomial")[1])
        self.assertIsNone(evaluate("1", "x/x", "polynomial")[1])

    def test_math(self):
        row = dict(prompt="Compute", answer_text=r"Thus $\boxed{\frac{2}{9}}.$")
        self.assertEqual(math_gold(row), r"\frac{2}{9}")
        for g in [
            r"\boxed{12} ways",
            r"\boxed{2}\boxed{3}",
            r"\boxed{1,234}",
            r"\boxed{x/x}",
        ]:
            with self.assertRaises(ValueError):
                math_gold(dict(row, answer_text=g))

    def test_approx(self):
        self.assertEqual(
            kind_of(dict(prompt="Estimate the value", gold="2.5 m")), "rubric"
        )
