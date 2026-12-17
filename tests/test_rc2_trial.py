from unittest import TestCase
from scripts.rc2.trial import render_new, draw, simulate


class Trial(TestCase):
    q = dict(uid="q", prompt="Distance?", gold="10 m", method="quantity")

    def test_allowlist(self):
        self.assertEqual(
            render_new(self.q), render_new(dict(self.q, gold="abc", notes="xyz"))
        )
        self.assertNotIn("10 m", render_new(self.q))

    def test_mock(self):
        self.assertTrue(simulate(self.q, 0, 0)["passed"])
        self.assertIsNone(simulate(self.q, 1, 0)["passed"])
        for i in range(3):
            row = simulate(self.q, 2, i)
            self.assertTrue(row["mock"])
            self.assertIsNone(row["score"])
            self.assertIsNone(row["cost_usd"])

    def test_draw(self):
        rows = [dict(uid=str(i), group=i % 2) for i in range(9)]

        def pick(p):
            return list(draw(p, lambda r: r["group"], 2, "test"))

        self.assertEqual(pick(rows), pick(rows[::-1]))
        self.assertEqual([r[3] for r in pick(rows)], [5, 5, 4, 4])
