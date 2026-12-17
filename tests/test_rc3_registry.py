from unittest import TestCase
from scripts.rc3.registry import score


class Routes(TestCase):
    def test_restore(self):
        q = dict(uid="q", origin="restore", gold=r"2\sqrt{2}", method="real")
        self.assertTrue(score(q, r"\sqrt{8}")["passed"])
        self.assertFalse(score(q, "8")["passed"])
        self.assertTrue(
            score(dict(q, gold=r"\{2,1\}", method="set"), r"\{1,2\}")["passed"]
        )

    def test_term(self):
        q = dict(uid="q", origin="supplement", gold="Co", method="term")
        self.assertTrue(score(q, "CO")["review_required"])
        self.assertIsNone(score(q, "CO")["score"])
        self.assertIsNone(score(q, "Co", "timeout")["passed"])
        self.assertEqual(
            score(dict(q, method="unknown"), "Co")["status"], "unsupported"
        )
