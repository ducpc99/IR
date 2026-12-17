from unittest import TestCase
from scripts.rc3.review import reasons


class Review(TestCase):
    def test_hold(self):
        self.assertIn("independent_review_pending", reasons("id", [], "choice"))
        self.assertIn("development_only", reasons("se:physics:543416", [], "quantity"))
        self.assertIn("term_overlap", reasons("id", ["term_overlap"], "term"))
