from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from scripts.rc2.build import build


class Recovery(TestCase):
    def test_existing(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(FileExistsError):
                build(Path(tmp))

    def test_interruption(self):
        with TemporaryDirectory() as tmp:
            with patch("scripts.rc2.source.run", side_effect=RuntimeError("stop")):
                with self.assertRaises(RuntimeError):
                    build(Path(tmp) / "target")
            self.assertEqual(list(Path(tmp).iterdir()), [])
