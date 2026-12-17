"""R17. Read-only candidate view. No gold-bearing record crosses the renderer."""

import re
from collections import Counter
from pathlib import Path
from scripts.p1.leakage import originals
from scripts.p1.taxonomy import MEDIA, LEAK
from scripts.p1.evaluation import render
from scripts.rc2.trial import render_new
from scripts.rc2.grading import clean
from scripts.rc2.source import RC, lines, read_json, export, write, require
from scripts.rc3.numeric import BASE


def candidates():
    for q in lines(RC / "queries.jsonl"):
        yield dict(
            uid=q["query_id"],
            origin="rc1",
            method=q["task_type"],
            gold=q["reference_answer"],
            **{
                k: q[k]
                for k in (
                    "split",
                    "domain",
                    "prompt",
                    "choices",
                    "answer_index",
                    "source",
                )
            }
        )
    restored = {q["uid"]: q for q in lines(BASE / "restored.jsonl")}
    for q in originals():
        if q["id"] not in restored:
            continue
        r = restored[q["id"]]
        yield dict(
            uid=q["id"],
            origin="restore",
            method=r["method"],
            gold=r["reference"],
            source=q["id"].split(":")[0],
            **{
                k: q[k]
                for k in ("split", "domain", "prompt", "choices", "answer_index")
            }
        )
    for q in lines(BASE / "supplement.jsonl"):
        yield dict(
            uid=q["uid"],
            origin="supplement",
            method=q["method"],
            gold=q["gold"],
            split="supplement",
            domain="chemistry_stem" if q["topic"] == "chemistry" else q["topic"],
            source="so_openq",
            prompt=q["prompt"],
            choices=[],
            answer_index=None,
        )


def request(q):
    k = q["method"]
    if k in ("real", "set", "quantity", "term"):
        return render_new(dict(prompt=q["prompt"], method=k))
    return render(q["prompt"], q["choices"], k)


def flags(q):
    text = q["prompt"]
    f = []
    if re.search(LEAK, text):
        f.append("answer_marker")
    if re.search(MEDIA, text):
        f.append("media")
    if not q["choices"] and re.search(
        r"(?im)(?:^|\s)[(]?A[.)]\s+.+?\s+[(]?B[.)]\s+|which of the following", text
    ):
        f.append("implicit_choice")
    if q["method"] == "term" and re.search(
        r"\b" + re.escape(clean(q["gold"])) + r"\b", text, re.I
    ):
        f.append("term_overlap")
    if re.search(
        r"(?i)\b(?:given answer|correct answer is|answer key|solution is)\b", text
    ):
        f.append("possible_hint")
    return f


def run(out: Path):
    pilot = set(read_json(BASE / "draft.json")["mock_only"])
    audit = []
    for q in candidates():
        s = request(q)
        require(
            s
            == request(
                dict(
                    q,
                    gold="SECRET",
                    answer_index=-1,
                    reference_answer="SECRET",
                    source="SECRET",
                    uid="SECRET",
                )
            ),
            "renderer",
        )
        audit.append(dict(uid=q["uid"], flags=flags(q), pilot=q["uid"] in pilot))
    export(out / "leakage_review.jsonl", audit)
    write(
        out / "R17.json",
        dict(
            rows=len(audit),
            renderer_mismatch=0,
            hold=sum(bool(r["flags"]) for r in audit),
            flags=Counter(k for r in audit for k in r["flags"]),
            pilot=Counter(k for r in audit if r["pilot"] for k in r["flags"]),
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
