import unittest
from fractions import Fraction
from scripts.p1.evaluation import grade, render, choice, number
from scripts.p1.polynomial import coefficients


class Grading(unittest.TestCase):
    def setUp(self):
        self.r = dict(
            id="sciq:1",
            prompt="Select",
            choices=list("0123456789"),
            answer_text="9",
            answer_index=9,
        )

    def test_mc(self):
        for v in ["J", "A or B?\nFinal answer: J", "J. 9", "9"]:
            self.assertTrue(grade(self.r, v)["passed"])
        self.assertFalse(grade(self.r, "A")["passed"])
        for v in ["J or A", "Answer: J\nAnswer: A", "J. 2", "K", ""]:
            self.assertIsNone(grade(self.r, v)["passed"])
        self.assertEqual(
            grade(dict(self.r, answer_index=-1), "J")["status"], "invalid_gold"
        )

    def test_index(self):
        self.assertEqual(choice("1", ["a", "b", "c"], "zero"), 1)
        self.assertEqual(choice("1", ["a", "b", "c"], "one"), 0)
        with self.assertRaises(ValueError):
            choice("0", ["a", "b", "c"], "one")

    def test_number(self):
        r = dict(id="svamp:1", answer_text="-0.5")
        for x in ["-1/2", "−.5", r"-\frac{1}{2}", "The answer is -0.50"]:
            self.assertTrue(grade(r, x)["passed"])
        for x in ["1/0", "2,12", "2 or 4", "nan", "10 kg", "0.5%"]:
            self.assertIsNone(grade(r, x)["passed"])
        self.assertEqual(number("1,234 kg", "kg"), 1234)
        self.assertTrue(grade(r, "-0.51", tolerance=Fraction(1, 100))["passed"])
        self.assertFalse(grade(r, "1")["passed"])

    def test_labels(self):
        r = dict(id="pubmedqa:2", prompt="Context\nQuestion: why", answer_text="yes")
        self.assertTrue(grade(r, "YES")["passed"])
        self.assertFalse(grade(r, "maybe")["passed"])
        self.assertIsNone(grade(r, "yes/no")["passed"])
        self.assertEqual(grade(dict(r, prompt="why"), "yes")["status"], "invalid_gold")

    def test_box(self):
        r = dict(
            id="hendrycks_math:1",
            prompt="Compute",
            answer_text=r"Thus $\boxed{\frac{1}{2}}$.",
        )
        self.assertTrue(grade(r, "0.5")["passed"])
        self.assertFalse(grade(r, "1")["passed"])
        self.assertIsNone(grade(r, "1 or 2")["passed"])
        self.assertEqual(
            grade(dict(r, prompt="Prove it"), "1")["status"], "unsupported"
        )
        self.assertEqual(
            grade(dict(r, answer_text=r"\boxed{1}\boxed{2}"), "2")["status"],
            "unsupported",
        )

    def test_isolation(self):
        self.assertNotIn("secret", render("question", ["p", "q", "s"], "choice"))
        for e in ("timeout", "api_error", "truncated", "evaluator_error"):
            self.assertIsNone(grade(self.r, "J", e)["passed"])
        for key in ("medquad", "ncert"):
            self.assertEqual(
                grade(dict(self.r, id=key + ":1"), "9")["status"], "unsupported"
            )

    def test_poly(self):
        self.assertEqual(coefficients("(x-1)*(x+1)"), coefficients("x^2-1"))
        self.assertNotEqual(coefficients("x"), coefficients("x+1"))
        for s in ["x/x", "1/0", "x^98", "x^0", "__import__('os')", "(((9^8)^8)^8)^8"]:
            with self.assertRaises(ValueError):
                coefficients(s)
