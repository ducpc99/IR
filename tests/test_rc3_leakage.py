from unittest import TestCase
from scripts.rc3.leakage import flags, request


class Leakage(TestCase):
    def test_term(self):
        q = dict(
            prompt="Is it a macrostate?", gold="Macrostate.", method="term", choices=[]
        )
        self.assertIn("term_overlap", flags(q))
        self.assertNotIn("SECRET", request(dict(q, gold="SECRET")))
        self.assertEqual(flags(dict(q, prompt="Which term applies?")), [])

    def test_markers(self):
        q = dict(
            prompt="Pick A. red B. blue\nAnswer: A",
            method="term",
            gold="test",
            choices=[],
        )
        self.assertEqual(set(flags(q)), {"implicit_choice", "answer_marker"})
