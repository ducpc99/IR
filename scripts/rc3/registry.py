"""R18. One versioned grading interface for RC1, restoration and supplements."""

from collections import Counter
from pathlib import Path
from scripts.p1.evaluation import grade, reference, ERRORS
from scripts.rc2.grading import evaluate
from scripts.rc3.numeric import compare, Policy
from scripts.rc3.leakage import candidates, lines, write, require, export


def original(q):
    return dict(q, id=q["uid"], answer_text=q["gold"])


def fixture(q):
    if q["method"] == "choice":
        return chr(65 + q["answer_index"])
    if q["origin"] == "rc1":
        return str(reference(original(q), q["method"]))
    return q["gold"]


def score(q: dict, response: str | None, status="ok", *, policy=Policy()):
    """Offline grading. Approval to send queries is a separate decision."""
    k = q["method"]

    def result(state, passed=None, reason=None):
        return dict(
            query_id=q["uid"],
            evaluator_id=q["origin"] + "/" + k,
            evaluator_version="rc3.1",
            status=state,
            passed=passed,
            score=None if passed is None else int(passed),
            reason=reason or state,
            review_required=state
            in ("review", "invalid_gold", "unsupported", "evaluator_error"),
        )

    if status != "ok":
        if status not in ERRORS:
            raise ValueError(status)
        return result(status)
    if q["origin"] == "rc1" or k == "choice" and q["origin"] == "restore":
        r = grade(original(q), response)
        return result(r["status"], r["passed"])
    if q["origin"] == "supplement" and k in ("real", "quantity"):
        why, ok = compare(q["gold"], response, k, policy)
        return result(
            "ok" if ok is not None else why if why.startswith("invalid") else "review",
            ok,
            why,
        )
    if (q["origin"], k) in {
        ("restore", "real"),
        ("restore", "set"),
        ("supplement", "term"),
    }:
        state, ok = evaluate(q["gold"], response, k)
        return result(state, ok)
    return result("unsupported")


def run(out: Path):
    counts = Counter()
    changed = []
    registry = []
    for q in candidates():
        text = fixture(q)
        r = score(q, text)
        counts[r["evaluator_id"]] += 1
        require(r["passed"] is True, q["uid"])
        if q["origin"] == "rc1":
            for t in (text, "Answer: 1\nAnswer: 2"):
                before = grade(original(q), t)
                after = score(q, t)
                if any(before[key] != after[key] for key in before):
                    changed.append(q["uid"])
        registry.append(
            dict(uid=q["uid"], route=r["evaluator_id"], self_check=r["passed"])
        )
    require(not changed, "RC1 regression")
    export(out / "routes.jsonl", registry)
    write(
        out / "R18.json",
        dict(
            total=len(registry),
            coverage=counts,
            rc1_regression=changed,
            kind="reference replay only",
            human_accuracy=None,
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
