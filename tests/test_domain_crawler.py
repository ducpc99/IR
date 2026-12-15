"""Unit tests for the Group 1 domain dataset registry, normalizer, and crawler CLI."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.crawl_domain_datasets import (
    STAGE_1_KEYS,
    main,
    merge_normalized_datasets,
)
from scripts.domain_registry import (
    DATASET_BY_KEY,
    DOMAIN_DATASETS,
    DOMAIN_LABELS,
    filter_datasets,
)
from scripts.normalizer import matches_row_filter, normalize_record, to_jsonable


class FakeImage:
    """Minimal stand-in for PIL.Image.Image to verify safe JSON serialization."""

    mode = "RGB"
    size = (640, 480)


class TestDomainRegistry(unittest.TestCase):
    def test_unique_keys_and_valid_domains(self) -> None:
        keys = [s.key for s in DOMAIN_DATASETS]
        self.assertEqual(len(keys), len(set(keys)), "Duplicate dataset keys found")
        for spec in DOMAIN_DATASETS:
            self.assertIn(spec.domain, DOMAIN_LABELS)
            self.assertIn(spec.difficulty, {"easy", "medium", "hard"})
            for mapped_diff in spec.config_difficulty_map.values():
                self.assertIn(mapped_diff, {"easy", "medium", "hard"})

    def test_all_eight_domains_populated(self) -> None:
        present = {s.domain for s in DOMAIN_DATASETS}
        self.assertEqual(present, set(DOMAIN_LABELS.keys()))

    def test_stage_1_keys_valid(self) -> None:
        for key in STAGE_1_KEYS:
            self.assertIn(key, DATASET_BY_KEY)

    def test_filter_datasets(self) -> None:
        math_easy = filter_datasets(domains=["math"], difficulties=["easy"])
        self.assertTrue(any(s.key == "gsm8k" for s in math_easy))
        self.assertFalse(any(s.key == "aime_2024" for s in math_easy))

        # ai2_arc has ARC-Challenge mapped to medium even though default is easy
        phys_med = filter_datasets(domains=["physics"], difficulties=["medium"])
        self.assertTrue(any(s.key == "ai2_arc" for s in phys_med))

        non_gated = filter_datasets(skip_gated=True)
        self.assertTrue(all(not s.gated for s in non_gated))
        self.assertLess(len(non_gated), len(DOMAIN_DATASETS))


class TestNormalizer(unittest.TestCase):
    def test_svamp_prompt_and_answer(self) -> None:
        spec = DATASET_BY_KEY["svamp"]
        rec = normalize_record(
            spec=spec,
            row={"Body": "There are 5 apples.", "Question": "How many after adding 3?", "Answer": 8},
            repo_id=spec.repo_id,
            config_name=None,
            split_name="test",
            index=0,
        )
        self.assertEqual(rec["id"], "svamp:default:test:0")
        self.assertIn("5 apples", rec["prompt"])
        self.assertIn("adding 3", rec["prompt"])
        self.assertEqual(rec["answer"], "8")
        self.assertEqual(rec["difficulty"], "easy")

    def test_math_dynamic_level_difficulty(self) -> None:
        spec = DATASET_BY_KEY["hendrycks_math"]
        r1 = normalize_record(spec, {"problem": "2+2", "solution": "4", "level": "Level 1"}, spec.repo_id, "algebra", "train", 0)
        r3 = normalize_record(spec, {"problem": "x^2=4", "solution": "2", "level": "Level 3"}, spec.repo_id, "algebra", "train", 1)
        r5 = normalize_record(spec, {"problem": "hard", "solution": "0", "level": "Level 5"}, spec.repo_id, "algebra", "train", 2)
        self.assertEqual(r1["difficulty"], "easy")
        self.assertEqual(r3["difficulty"], "medium")
        self.assertEqual(r5["difficulty"], "hard")

    def test_arc_config_difficulty_and_choices(self) -> None:
        spec = DATASET_BY_KEY["ai2_arc"]
        row = {
            "question": "Which planet is red?",
            "choices": {"label": ["A", "B"], "text": ["Mars", "Venus"]},
            "answerKey": "A",
        }
        rec = normalize_record(spec, row, spec.repo_id, "ARC-Challenge", "test", 7)
        self.assertEqual(rec["difficulty"], "medium")
        self.assertEqual(rec["choices"], ["Mars", "Venus"])
        self.assertEqual(rec["answer"], "A")

    def test_medmcqa_and_pubmedqa(self) -> None:
        medmcqa = DATASET_BY_KEY["medmcqa"]
        rec = normalize_record(
            medmcqa,
            {"question": "Q?", "opa": "A1", "opb": "B2", "opc": "C3", "opd": "D4", "cop": 1},
            medmcqa.repo_id,
            None,
            "validation",
            0,
        )
        self.assertEqual(rec["choices"], ["A1", "B2", "C3", "D4"])
        self.assertEqual(rec["answer"], "1 (B2)")

        pubmedqa = DATASET_BY_KEY["pubmedqa"]
        p_rec = normalize_record(
            pubmedqa,
            {
                "question": "Does drug X work?",
                "context": {"contexts": ["Study showed efficacy.", "Sample n=100."]},
                "final_decision": "yes",
            },
            pubmedqa.repo_id,
            "pqa_labeled",
            "train",
            0,
        )
        self.assertIn("Study showed efficacy.", p_rec["prompt"])
        self.assertEqual(p_rec["answer"], "yes")

    def test_bfcl_filename_difficulty(self) -> None:
        spec = DATASET_BY_KEY["bfcl"]
        r_easy = normalize_record(spec, {"question": [[{"role": "user", "content": "Call f"}]]}, spec.repo_id, "s", "snapshot", 0, "BFCL_v3_simple.json")
        r_hard = normalize_record(spec, {"question": [[{"role": "user", "content": "Call f"}]]}, spec.repo_id, "m", "snapshot", 1, "BFCL_v3_multi_turn_base.json")
        self.assertEqual(r_easy["difficulty"], "easy")
        self.assertEqual(r_hard["difficulty"], "hard")
        self.assertIn("Call f", r_easy["prompt"])

    def test_row_filter_and_image_sanitization(self) -> None:
        self.assertTrue(matches_row_filter({"category": "Biology"}, {"category": ["biology"]}))
        self.assertFalse(matches_row_filter({"category": "physics"}, {"category": ["biology"]}))

        sanitized = to_jsonable({"img": FakeImage(), "raw": b"abc", "nested": {"x": 1}})
        # Must serialize cleanly to JSON without raising TypeError
        dumped = json.dumps(sanitized)
        self.assertIn('"image"', dumped)
        self.assertIn('"bytes"', dumped)


class TestMergeAndCli(unittest.TestCase):
    def test_merge_dedupes_preferring_specific_domain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bio_dir = root / "biology" / "mmlu_pro_biology"
            stem_dir = root / "chemistry_stem" / "mmlu_pro"
            bio_dir.mkdir(parents=True)
            stem_dir.mkdir(parents=True)

            shared_prompt = "What is ATP?"
            bio_rec = {"id": "1", "domain": "biology", "difficulty": "medium", "repo_id": "TIGER-Lab/MMLU-Pro", "split": "test", "prompt": shared_prompt}
            stem_dup = {"id": "2", "domain": "chemistry_stem", "difficulty": "medium", "repo_id": "TIGER-Lab/MMLU-Pro", "split": "test", "prompt": shared_prompt}
            stem_uniq = {"id": "3", "domain": "chemistry_stem", "difficulty": "hard", "repo_id": "TIGER-Lab/MMLU-Pro", "split": "test", "prompt": "What is pH?"}

            (bio_dir / "normalized.jsonl").write_text(json.dumps(bio_rec) + "\n", encoding="utf-8")
            (stem_dir / "normalized.jsonl").write_text(json.dumps(stem_dup) + "\n" + json.dumps(stem_uniq) + "\n", encoding="utf-8")

            summary = merge_normalized_datasets(root, dedupe=True)
            self.assertEqual(summary["total_written"], 2)
            self.assertEqual(summary["duplicates_removed"], 1)
            self.assertEqual(summary["by_domain"], {"biology": 1, "chemistry_stem": 1})

    def test_cli_list_and_dry_run(self) -> None:
        rc_list = main(["--list"])
        self.assertEqual(rc_list, 0)
        rc_dry = main(["--stage", "1", "--skip-gated", "--dry-run"])
        self.assertEqual(rc_dry, 0)


if __name__ == "__main__":
    unittest.main()
