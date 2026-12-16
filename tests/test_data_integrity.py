"""Offline regression tests exercising the crawler with an in-memory HF dataset."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from scripts.crawl_domain_datasets import crawl_dataset, merge_normalized_datasets
from scripts.domain_registry import DATASET_BY_KEY
from scripts.normalizer import normalize_record


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.spec = DATASET_BY_KEY["gsm8k"]
        self.folder = self.root / self.spec.domain / self.spec.key
        self.rows = [{"question": "Q1", "answer": "1"}, {"question": "Q2", "answer": "2"}]
        self.load = Mock(return_value={"train": self.rows, "test": self.rows})
        fake = SimpleNamespace(DatasetDict=dict, load_dataset=self.load, get_dataset_config_names=None)
        modules = patch.dict(sys.modules, {"datasets": fake})
        modules.start()
        self.addCleanup(modules.stop)

    def run_crawl(self, limit=None, raw=False, overwrite=False):
        return crawl_dataset(self.spec, self.root, None, limit, overwrite, raw, 1, 0)

    def test_unsafe_prompts(self):
        for row in ({"unknown_question": "2+2", "answer": "4"},
                    {"question": {"answer": "4"}}, {"question": "  "},
                    {"context": "ctx", "question": None},
                    {"prompt": [{"role": "assistant", "content": "4"}]}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                normalize_record(self.spec, row, "demo", None, "test", 0)

    def test_reject_and_continue(self):
        self.load.return_value["train"] = [{"answer": "SECRET"}, *self.rows]
        meta = self.run_crawl(1)
        self.assertEqual(meta["num_records"], 2)
        self.assertNotIn("SECRET", (self.folder / "normalized.jsonl").read_text())
        self.assertEqual(meta["num_rejected"], 1)
        self.assertEqual(json.loads((self.folder / "rejected.jsonl").read_text())["index"], 0)

    def test_missing_splits(self):
        for data in ({"train": self.rows}, {"dev": self.rows}):
            self.load.return_value = data
            with self.subTest(data=data):
                self.assertEqual(self.run_crawl(overwrite=True)["status"], "failed")

    def test_resume(self):
        self.assertEqual(self.run_crawl(1)["num_records"], 2)
        self.assertEqual(self.run_crawl()["num_records"], 4)
        self.run_crawl()
        self.assertEqual(self.load.call_count, 2)
        self.run_crawl(raw=True)
        raw = self.folder / "raw.jsonl"
        self.assertEqual(len(raw.read_text().splitlines()), 4)
        raw.write_text("")
        self.run_crawl(raw=True)
        self.assertEqual(self.load.call_count, 4)
        (self.folder / "normalized.jsonl").write_text("")
        self.run_crawl(raw=True)
        self.assertEqual(self.load.call_count, 5)

    def test_no_stale_merge_after_failure(self):
        self.run_crawl()
        self.load.side_effect = RuntimeError("offline")
        self.assertEqual(self.run_crawl(overwrite=True)["status"], "failed")
        self.assertEqual(merge_normalized_datasets(self.root)["total_written"], 0)

    def test_merge_preserves_choices_and_test(self):
        self.folder.mkdir(parents=True)
        rows = [
            dict(prompt="Q ?", choices=["A", "B"], split="train", repo_id="a"),
            dict(prompt="Q ?", choices=["A", "C"], split="train", repo_id="a"),
            dict(prompt=" Q   ?", choices=["A", "B"], split="test", repo_id="b"),
        ]
        (self.folder / "normalized.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
        merge_normalized_datasets(self.root)
        out = [json.loads(line) for line in (self.root / "all_normalized.jsonl").read_text().splitlines()]
        self.assertCountEqual([(r["split"], r["choices"][1]) for r in out], [("train", "C"), ("test", "B")])
        self.assertEqual(merge_normalized_datasets(self.root, dedupe=False)["total_written"], 3)

    def test_sciq_choices(self):
        positions = set()
        for i in range(30):
            row = dict(question=f"Q{i}", correct_answer="yes", distractor1="no", distractor2="x", distractor3="y")
            rec = normalize_record(DATASET_BY_KEY["sciq"], row, "demo", None, "test", i)
            positions.add(rec["choices"].index(rec["answer"]))
        self.assertGreater(len(positions), 1)

    def test_partial_failure_preserves_previous_file(self):
        self.run_crawl()
        path = self.folder / "normalized.jsonl"
        previous = path.read_bytes()
        self.load.return_value["test"] = [{"answer": "no prompt"}]
        meta = self.run_crawl(overwrite=True)
        self.assertEqual(meta["status"], "failed")
        self.assertEqual(meta["num_records"], 0)
        self.assertEqual(path.read_bytes(), previous)

    def test_merge_requires_valid_metadata_in_cli_mode(self):
        self.run_crawl()
        meta = self.folder / "metadata.json"
        for content in ("{}", "{", "null"):
            meta.write_text(content)
            result = merge_normalized_datasets(self.root, require_metadata=True)
            self.assertEqual(result["total_written"], 0)
        meta.unlink()
        result = merge_normalized_datasets(self.root, require_metadata=True)
        self.assertEqual(result["total_written"], 0)

    def test_code_whitespace(self):
        prompt = "def f():\n    "
        rec = normalize_record(DATASET_BY_KEY["humaneval"], {"prompt": prompt}, "demo", None, "test", 0)
        self.assertEqual(rec["prompt"], prompt)

    def test_deterministic_shuffling(self):
        for row in ({"Question": "Q?", "Correct Answer": "yes", "Incorrect Answer 1": "no"},
                    {"question": "Q?", "ideal": "yes", "distractors": ["no"]}):
            a, b = [normalize_record(self.spec, row, "demo", None, "test", i) for i in range(2)]
            self.assertEqual(a["choices"], b["choices"])
            self.assertCountEqual(a["choices"], ["yes", "no"])
            self.assertEqual(a["answer"], "yes")

    def test_snapshot_fallback_isolates_attempts(self):
        from dataclasses import replace
        self.spec = replace(self.spec, splits=None, snapshot_fallback=True)

        def snapshot_download(local_dir, **kwargs):
            folder = Path(local_dir)
            folder.mkdir()
            data = [{"unexpected": "bad"}, {"question": "valid", "answer": "ok"}]
            (folder / "questions.json").write_text(json.dumps(data))

        self.load.side_effect = RuntimeError("use snapshot")
        hub = SimpleNamespace(snapshot_download=snapshot_download)
        with patch.dict(sys.modules, {"huggingface_hub": hub}):
            meta = self.run_crawl(raw=True)
        self.assertEqual(meta["num_rejected"], 1)
        self.assertEqual(meta["num_records"], 1)
        self.assertEqual(meta["splits_downloaded"], ["snapshot"])
        self.assertEqual(len((self.folder / "raw.jsonl").read_text().splitlines()), 2)
