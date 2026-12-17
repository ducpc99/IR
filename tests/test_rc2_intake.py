from unittest import TestCase
from scripts.rc2.intake import issues, neighbors


class Intake(TestCase):
    def test_cross(self):
        a = dict(uid="a", prompt="Find a number equal to 10")
        b = dict(a, uid="b")
        c = dict(uid="c", prompt="Find a number equal to 11")
        p = neighbors([a, b], [c])
        self.assertEqual(len(p), 3)
        self.assertEqual(sum(r["exact"] for r in p), 1)

    def test_out(self):
        self.assertIn(
            "media_or_table",
            issues(dict(uid="x", prompt="Using the diagram below find x", gold="2")),
        )

    def test_unrelated(self):
        self.assertFalse(
            neighbors(
                [dict(uid="a", prompt="How far is the moon?")],
                [dict(uid="b", prompt="Find the sum of two squares")],
            )
        )
