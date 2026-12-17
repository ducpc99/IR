from scripts.rc2.review import case_distinct
from unittest import TestCase


class Prior(TestCase):
    def test_keep_case(self):
        self.assertTrue(case_distinct(["AA", "Aa", "aa"]))
        self.assertTrue(case_distinct(["r/R", "R/r"]))
        self.assertFalse(case_distinct(["r", "r"]))
        self.assertFalse(case_distinct(["r", "r "]))
