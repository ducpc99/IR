"""R22. Reconcile each unique RC2 decision with current flags, preserving source data."""

from pathlib import Path
from collections import Counter
from scripts.rc3.distribution import screen
from scripts.rc3.leakage import (
    BASE,
    RC,
    lines,
    read_json,
    write,
    export,
    require,
    candidates,
)
from scripts.p1.leakage import originals
from scripts.check_balance import source_from_id


def resolution(action, flags):
    if action in ("hold", "hold_new"):
        return "prior_hold"
    if action not in ("retain", "restore_candidate", "new_candidate"):
        raise ValueError(action)
    return "review" if flags else "technical"


def run(out: Path):
    holds = screen(out)
    links = {
        p[k]
        for p in lines(RC / "pairs.jsonl")
        if p["action"] == "REVIEW"
        for k in ("left", "right")
    }
    require(not links.intersection(holds), "unresolved pair")
    outcomes = []
    technical = set()
    counts = Counter()
    for r in lines(BASE / "ledger.jsonl"):
        uid = r["uid"]
        action = r["action"]
        reasons = holds.get(uid, [])
        decision = resolution(action, reasons)
        require((uid in holds) == (decision != "prior_hold"), uid)
        if decision == "technical":
            technical.add(uid)
        outcomes.append(
            dict(
                uid=uid,
                previous=action,
                decision=decision,
                prior_reason=r["reason"],
                flags=reasons,
                approved=False,
            )
        )
        counts[action + "/" + decision] += 1
    require(len(outcomes) == len({r["uid"] for r in outcomes}), "duplicates")
    require(
        len(technical) == read_json(out / "R21.json")["rc3_technical"]["n"], "totals"
    )
    export(out / "decisions.jsonl", outcomes)
    write(out / "technical_ids.json", sorted(technical))
    sciq = Counter(
        "technical" if r["id"] in technical else "review"
        for r in originals()
        if source_from_id(r["id"]) == "sciq"
    )
    hints = Counter()
    for q in candidates():
        if "possible_hint" in holds[q["uid"]]:
            hints[
                "solution_is" if "solution is" in q["prompt"].lower() else "other"
            ] += 1
    write(
        out / "R22.json",
        dict(
            ledger=len(outcomes),
            transitions=counts,
            removed_from_technical=len(holds) - len(technical),
            technical=len(technical),
            newly_released=0,
            sciq_original_label=sciq,
            hint_text=hints,
            external_pairs_held=sum(1 for _ in lines(BASE / "external_pairs.jsonl")),
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
