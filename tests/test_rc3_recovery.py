from unittest import TestCase
from scripts.rc3.recovery import resolution


class Recovery(TestCase):
    def test_no_promotion(self):
        self.assertEqual(resolution("hold", []), "prior_hold")
        self.assertEqual(
            resolution("restore_candidate", ["development_only"]), "review"
        )
        self.assertEqual(resolution("retain", []), "technical")
        with self.assertRaises(ValueError):
            resolution("unknown", [])
