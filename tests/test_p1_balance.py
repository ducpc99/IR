from scripts.p1.balance import stratify, compare
import unittest


class Balance(unittest.TestCase):
    def test_rotation(self):
        d = [{"k": i % 3, "i": i} for i in range(20)]
        a = stratify(d, ("k",))
        self.assertEqual(a, stratify(d, ("k",)))
        self.assertEqual(len(set(x["k"] for x in a[:3])), 3)
        self.assertEqual(len(set(x["i"] for x in a)), 20)

    def test_limits(self):
        d = [
            dict(
                original_domain=k,
                flags=[],
                task_type="choice",
                dataset_source="s",
                split="train",
            )
            for k in "aaab"
        ]
        self.assertEqual(len(compare(d)["C"]), 2)
        d[-1]["flags"] = ["review"]
        self.assertFalse(compare(d)["B"])
