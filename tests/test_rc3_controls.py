from unittest import TestCase
from tempfile import TemporaryDirectory
from scripts.rc3.controls import Journal, negative


class Control(TestCase):
    def test_resume(self):
        with TemporaryDirectory() as d:
            p = d + "/db"
            a = dict.fromkeys(Journal.fields, "x")
            a.update(attempt=1, cost_usd=1, status="timeout")
            j = Journal(p)
            j.add(a)
            j.close()
            j = Journal(p)
            j.add(a)
            with self.assertRaises(ValueError):
                j.add(dict(a, cost_usd=2))
            b = dict(a, attempt=2, status="ok", cost_usd=2)
            j.add(b)
            self.assertEqual(j.results(), ([b], 3))
            j.close()

    def test_controls(self):
        for k, g, expected in [
            ("real", "0", None),
            ("term", "word", None),
            ("quantity", "1 m", False),
        ]:
            self.assertIs(
                negative(dict(uid="x", method=k, gold=g, origin="supplement"))[
                    "passed"
                ],
                expected,
            )
