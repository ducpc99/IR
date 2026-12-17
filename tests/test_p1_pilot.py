import json, unittest
from scripts.p1.pilot import cost, result, MODEL_FIELDS, RESULT_FIELDS, request


class Flow(unittest.TestCase):
    def test_cost(self):
        self.assertEqual(cost(1000, 500, 1, 2), 0.002)
        self.assertIsNone(cost(1000, None, 1, 2))
        with self.assertRaises(ValueError):
            cost(-1, 0, 0, 1)

    def test_roundtrip(self):
        m = dict.fromkeys(MODEL_FIELDS)
        q = dict(
            query_id="gsm8k:1",
            reference_answer="99881",
            task_type="number",
            choices=None,
            prompt="What?",
            evaluator_id="number_rc1",
        )
        self.assertNotIn("99881", request(q))
        rec = json.loads(json.dumps(result(q, m, None, "timeout")))
        self.assertEqual(set(rec), set(RESULT_FIELDS))
        self.assertIsNone(rec["score"])
        self.assertEqual(rec["status"], "timeout")
