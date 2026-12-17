from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from scripts.rc3.build import build, key


class Release(TestCase):
    def test_abort(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(FileExistsError):
                build(root)
            with patch(
                "scripts.rc3.numeric.run", side_effect=RuntimeError("mock interruption")
            ):
                with self.assertRaises(RuntimeError):
                    build(root / "release")
            self.assertFalse(list(root.iterdir()))

    def test_preserve_case(self):
        self.assertNotEqual(key("Aa"), key("AA"))
        self.assertEqual(key("A  B"), key("A B"))
