from scripts.p1.taxonomy import flag, classify
import unittest


class Taxonomy(unittest.TestCase):
    def test_case(self):
        r = dict(
            id="sciq:a",
            domain="chemistry_stem",
            prompt="See the figure below",
            choices=["R", "r"],
            split="train",
            source_split="train",
        )
        m = classify(r, {}, {}, set())
        self.assertEqual(set(m["flags"]), {"case_sensitive_options", "media_or_table"})
        self.assertEqual(m["normalized_domain"], "science_mixed")
        self.assertEqual(r["choices"], ["R", "r"])

    def test_missing(self):
        self.assertIn(
            "context", flag(dict(id="pubmedqa:0", prompt="Question: abc", choices=None))
        )
