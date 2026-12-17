"""R20. Freeze the blind review frame. This build cannot authorize model calls."""

import csv
from collections import Counter
from pathlib import Path
from scripts.rc3.numeric import BASE
from scripts.rc3.leakage import (
    candidates,
    request,
    read_json,
    write,
    export,
    lines,
    require,
)


def read_ids(path):
    with path.open() as f:
        return {r["uid"] for r in csv.DictReader(f)}


def reasons(uid, flags, method):
    result = ["independent_review_pending", "rights_pending"]
    if uid == "se:physics:543416":
        result.append("development_only")
    if method in ("quantity", "real"):
        result.append("precision_pending")
    if method == "term":
        result.append("aliases_pending")
    return result + flags


def run(out: Path):
    draft = read_json(BASE / "draft.json")
    ids = draft["mock_only"]
    priority = read_ids(BASE / "priority.csv")
    overlap = priority & read_ids(BASE / "audit_new.csv")
    connect = set(draft["connectivity_pending"])
    require(connect <= priority <= set(ids) and len(ids) == len(set(ids)), "draft")
    flags = {r["uid"]: r["flags"] for r in lines(out / "leakage_review.jsonl")}
    pool = {q["uid"]: q for q in candidates() if q["uid"] in ids}
    forms = []
    for uid in ids:
        q = pool[uid]
        require(q["split"] in ("train", "supplement"), "split")
        forms.append(
            dict(
                uid=uid,
                domain=q["domain"],
                method=q["method"],
                connection=uid in connect,
                separate_auditor=uid in overlap,
                hold=reasons(uid, flags[uid], q["method"]),
                decision="PENDING",
            )
        )
    export(out / "review_queue.jsonl", forms)
    export(
        out / "blind_local.jsonl", (dict(uid=k, input=request(pool[k])) for k in ids)
    )
    with (out / "decisions.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "uid reviewer independent_solution evidence context_ok gold_ok precision_rule rights_ok leakage_resolved second_reader decision".split()
        )
        for k in ids:
            w.writerow([k] + [""] * 10)
    write(out / "approved_ids.json", [])
    write(
        out / "R20.json",
        dict(
            draft=len(ids),
            priority=len(priority),
            connectivity=len(connect),
            overlap=len(overlap),
            pilot_alerts=sum(bool(flags[u]) for u in ids),
            connection_alerts=sum(bool(flags[u]) for u in connect),
            human_reviewed=0,
            approved=0,
            reasons=Counter(x for r in forms for x in r["hold"]),
            status="BLOCKED",
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
