import gzip
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from scripts import balance_dataset as b


class BalanceTests(unittest.TestCase):
    def test_compressed_inputs_and_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.jsonl"
            with gzip.open(path.with_suffix(".jsonl.gz"), "wt", encoding="utf-8") as stream:
                stream.write('{"prompt":"Vật lý"}\n')
            self.assertEqual(list(b.rows(path)), [{"prompt": "Vật lý"}])
            path.write_text('{"prompt":"Toán"}\n', encoding="utf-8")
            self.assertEqual(list(b.rows(path)), [{"prompt": "Toán"}])

    def test_science_no_rationale_or_answer_in_prompt(self):
        check = dict(problem_valid=True, in_scope=True, answer="B", rationale="not for model")
        row = dict(source_row_id=42, domain="PHYSICS", expected_answer="B",
                   input=b.PREFIX+"\n\nWhat is x?\nA: one\nB: two\nC: three",
                   source_verification={"A": check, "B": check})
        item = b.science_row(row, "physics")
        self.assertEqual(item["prompt"], "What is x?")
        self.assertEqual(item["answer_text"], "two")
        self.assertEqual(set(item), {*b.FIELDS, "dataset"})
        self.assertIsNone(b.science_row(dict(row, source_verification=None), "physics"))
        self.assertIsNone(b.science_row(dict(row, expected_answer="A"), "physics"))

    def test_stratified_splits(self):
        pool = [dict(domain=d, id=f"{d}:{i}", dataset="demo", repo_id="demo",
                     prompt=f"Question {d} {i}?", choices=None, answer_index=None, answer_text="ok",
                     difficulty="easy", sampling_tier="easy", tier_basis="legacy", proxy_score=123)
                for d in b.DOMAINS for i in range(10)]
        with tempfile.TemporaryDirectory() as tmp, patch.object(b,"prepare",return_value={}), \
                patch.object(b,"sample",return_value=pool):
            report = b.build(Path(tmp), quota=10)
            self.assertEqual(report["per_domain"], 10)
            seen = set()
            for name, expected in (("train",8),("validation",1),("test",1)):
                items = list(b.rows(Path(tmp)/(name+".jsonl")))
                counts = Counter(r["domain"] for r in items)
                self.assertEqual(set(counts), set(b.DOMAINS))
                self.assertEqual(set(counts.values()),{expected})
                for r in items:
                    self.assertFalse({"difficulty", "sampling_tier", "tier_basis", "proxy_score"} & r.keys())
                    self.assertFalse({"dataset", "repo_id"} & r.keys())
                    self.assertNotIn(r["id"],seen)
                    seen.add(r["id"])
            self.assertEqual(len(seen),50)

    def test_quota(self):
        with self.assertRaises(ValueError):
            b.build(Path("unused"), quota=7)
