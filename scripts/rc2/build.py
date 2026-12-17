"""R15. Atomic fresh build and independent checks on serialized records."""

from pathlib import Path
import tempfile, sys
from collections import Counter
from scripts.rc2 import source, intake, review, grading, integrate, trial
from scripts.rc2.source import lines, read_json, write, require, RC, sha, RAW
from scripts.p1.leakage import originals


def check(out: Path):
    source.baseline()
    ledger = list(lines(out / "ledger.jsonl"))
    actions = {r["uid"]: r["action"] for r in ledger}
    require(len(actions) == len(ledger), "ledger")
    raw = {r["id"]: r for r in originals()}
    require(
        set(raw)
        == {
            k
            for k, a in actions.items()
            if a in ("retain", "restore_candidate", "hold")
        },
        "missing",
    )
    active = {r["query_id"] for r in lines(RC / "queries.jsonl")}
    require(active == {u for u, a in actions.items() if a == "retain"}, "RC1")
    for r in lines(out / "restored.jsonl"):
        q = raw[r["uid"]]
        require(
            r["split"] == q["split"]
            and r["reference"]
            and q["prompt"].strip()
            and actions[r["uid"]] == "restore_candidate",
            "restore",
        )
        if q["choices"]:
            require(
                0 <= q["answer_index"] < len(q["choices"])
                and q["choices"][q["answer_index"]] == r["reference"],
                "choice",
            )
        else:
            require(r["reference"] in q["answer_text"], "math reference")
        active.add(r["uid"])
    dev = {r["uid"] for r in lines(out / "survey.jsonl")}
    new = list(lines(out / "supplement.jsonl"))
    byline = {r["line"]: r for r in new}
    require(
        len(new) == len(byline) == len({r["link"] for r in new}), "duplicate provenance"
    )
    for i, q in enumerate(lines(RAW), 1):
        if i not in byline:
            continue
        r = byline.pop(i)
        require(
            (r["prompt"], r["uuid"], r["link"], r["gold"])
            == (
                q["problem"].strip(),
                q["uuid"],
                q["metadata"]["QuestionLink"],
                q["expected_answer"].strip(),
            ),
            "source",
        )
        require(
            actions[r["uid"]] == "new_candidate"
            and r["uid"] not in dev
            and r["method"] != "rubric",
            "supplement",
        )
        active.add(r["uid"])
    require(not byline and len(active) == read_json(out / "R13.json")["total"], "count")
    texts = [" ".join(r["prompt"].split()) for r in new]
    require(
        len(texts) == len(set(texts))
        and not set(texts) & {" ".join(r["prompt"].split()) for r in raw.values()},
        "stem",
    )
    draft = read_json(out / "draft.json")
    ids = draft["mock_only"]
    require(
        not draft["approved"]
        and set(ids) <= active
        and set(ids).isdisjoint(read_json(out / "math_development.json")),
        "approval",
    )
    inputs = list(lines(out / "mock_inputs.jsonl"))
    require(
        len(inputs) == len(ids)
        and all(set(x) == {"input"} and x["input"].strip() for x in inputs),
        "input",
    )
    rows = list(lines(out / "mock_results.jsonl"))
    require(
        Counter((r["query_id"], r["model_id"]) for r in rows)
        == Counter((k, "mock-" + str(j)) for k in ids for j in range(3)),
        "matrix",
    )
    for r in rows:
        require(r["mock"] and r["cost_usd"] is None and r["latency_ms"] is None, "mock")
        if r["status"] != "ok":
            require(r["passed"] is None and r["score"] is None, "null")
        if r["model_id"] == "mock-0":
            require(r["passed"] is True, "fixture")
        else:
            require(r["passed"] is not True, "wrong fixture")
    write(
        out / "R15.json",
        dict(
            technical=len(active),
            verified_release=False,
            provenance_checked=len(new),
            tracked=len(actions),
            matrix_rows=len(rows),
            sha256={
                p.name: sha(p) for p in sorted(out.iterdir()) if p.name != "R15.json"
            },
        ),
    )


def build(dest: Path):
    if dest.exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp) / "work"
        for stage in (source, intake, review, grading, integrate, trial):
            print(stage.__name__, flush=True)
            stage.run(out)
        check(out)
        out.rename(dest)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
