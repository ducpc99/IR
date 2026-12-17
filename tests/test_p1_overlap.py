import random, unittest, tempfile, json
from itertools import combinations
from pathlib import Path
from scripts.p1.leakage import candidates, detect, norm, template


class Overlap(unittest.TestCase):
    def test_prefix(self):
        rng = random.Random(5)
        s = [set(rng.sample(range(15), rng.randint(1, 10))) for _ in range(90)]
        brute = {
            (i, j)
            for i, j in combinations(range(len(s)), 2)
            if 2 * len(s[i] & s[j]) >= len(s[i] | s[j])
        }
        self.assertEqual(brute, {(i, j) for i, j, _ in candidates(s)})

    def test_unicode(self):
        self.assertEqual(norm("Ａ   1"), "A 1")
        self.assertEqual(template("Find x given 42"), template("Find y given 31"))

    def test_conflict(self):
        a = dict(
            id="a",
            prompt="Which of the following eight numbers is smaller than five?",
            choices=["2", "7"],
            answer_text="2",
            split="train",
        )
        b = dict(a, id="b", split="test", choices=["7", "2"], answer_text="7")
        with tempfile.TemporaryDirectory() as t:
            d = detect([a, b], [], Path(t))
            self.assertEqual(d["gold_conflicts"], 1)
            self.assertIn(
                "permutation", json.loads((Path(t) / "pairs.jsonl").read_text())["tags"]
            )
