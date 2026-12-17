import tempfile, unittest, csv
from pathlib import Path
from unittest.mock import patch
from scripts.p1.verify import sample, require
from scripts.p1.build import build


class QA(unittest.TestCase):
    def test_weight(self):
        d = {
            str(i): dict(source="a" if i < 20 else "b", split="train")
            for i in range(21)
        }
        with tempfile.TemporaryDirectory() as p:
            file = Path(p) / "human_review.csv"
            sample(d, Path(p), 6)
            before = file.read_bytes()
            sample(d, Path(p), 6)
            self.assertEqual(before, file.read_bytes())
            with file.open() as f:
                checks = list(csv.DictReader(f))
            self.assertTrue(all(not r["verdict"] for r in checks))
            self.assertIn("20", [r["query_id"] for r in checks])

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "rc"
            with patch(
                "scripts.p1.build.leakage.run", side_effect=RuntimeError("interrupted")
            ):
                with self.assertRaises(RuntimeError):
                    build(target, True)
            self.assertFalse(target.exists())
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_reject(self):
        with self.assertRaises(ValueError):
            require(False, "invalid")

    def test_interfaces(self):
        from scripts.p1 import leakage, taxonomy, balance, select, pilot

        for stage in (leakage, taxonomy, balance, select, pilot):
            self.assertTrue(callable(stage.run))
