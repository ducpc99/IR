from scripts.rc2.source import select
from unittest import TestCase


class Sampling(TestCase):
    def test_stable(self):
        items = [dict(uid=str(i), sub=str(i % 3)) for i in range(50)]
        a = select(items, 12, "d")
        self.assertEqual(a, select(items[::-1], 12, "d"))
        self.assertEqual(len({r["sub"] for r in a[:3]}), 3)
