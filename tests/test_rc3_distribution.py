from unittest import TestCase
from scripts.rc3.distribution import describe


class Distribution(TestCase):
    def test_counts(self):
        self.assertIsNone(describe([])["observed_ungraded_fraction"])
        q = dict(
            domain="x",
            origin="rc1",
            method="choice",
            source="s",
            split="train",
            prompt="abc",
            choices=["a", "b", "c"],
            answer_index=2,
        )
        self.assertEqual(describe([q])["tables"]["position"], {"s/3/3": 1})
