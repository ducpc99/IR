"""Account for every RC1 review flag and all incident edges, retaining splits."""

from collections import Counter, defaultdict
import re
from scripts.rc2.source import RC, Path, lines, select, require
from scripts.p1.leakage import export, write, originals

ADV = "requires_rubric_or_symbolic"


def case_distinct(opts: list) -> bool:
    pairs = [
        (a, b)
        for i, a in enumerate(opts)
        for b in opts[i + 1 :]
        if a.strip().lower() == b.strip().lower()
    ]
    return bool(pairs) and all(
        len(a) == len(b)
        and a != b
        and all(
            x.isascii() and x.isalpha() and x.lower() == y.lower()
            for x, y in zip(a, b)
            if x != y
        )
        for a, b in pairs
    )


def run(out: Path):
    raw = {r["id"]: r for r in originals()}
    links = defaultdict(list)
    outside = []
    for p in lines(RC / "pairs.jsonl"):
        if p["action"] != "REVIEW":
            continue
        a, b = p["left"], p["right"]
        links[a].append(b)
        if b in raw:
            links[b].append(a)
        else:
            require(b.startswith("ra:"), "unexpected holdout")
            reason = (
                "number_variant"
                if b in ("ra:full:3983", "ra:full:4405")
                else (
                    "generic_stem"
                    if b in ("ra:full:4045", "ra:full:2405")
                    else "unknown"
                )
            )
            outside.append(dict(left=a, right=b, signal=reason, decision="UNRESOLVED"))
    ledger = []
    math = []
    types = Counter()
    single = Counter()
    for m in lines(RC / "review.jsonl"):
        uid = m["query_id"]
        r = raw[uid]
        f = set(m["flags"])
        decision = "HOLD"
        require(("pair_review" in f) == bool(links[uid]), uid)
        if f == {ADV}:
            category = "advanced"
            if m["dataset_source"] == "hendrycks_math":
                decision = "CHECK_MATH"
                if r["split"] == "train":
                    math.append(dict(uid=uid, sub=uid.split(":")[1]))
        elif f == {"pair_review"}:
            category = "pairs"
            single[
                (
                    "external"
                    if any(x.startswith("ra:") for x in links[uid])
                    else (
                        "cross_split"
                        if any(raw[x]["split"] != r["split"] for x in links[uid])
                        else "within_split"
                    )
                )
            ] += 1
        elif ADV in f:
            category = "both_pair" if "pair_review" in f else "both_content"
        else:
            category = "content"
            if (
                f == {"case_sensitive_options"}
                and case_distinct(r["choices"])
                and r["domain"] in ("physics", "biology")
            ):
                decision = "CASE_DISTINCT"
            elif "media_or_table" in f:
                decision = "NEED_CONTEXT"
            elif "math_delimiters" in f:
                decision = "CHECK_DELIMITERS"
        types[category] += 1
        ledger.append(
            dict(
                uid=uid,
                category=category,
                flags=sorted(f),
                route=decision,
                related=len(links[uid]),
                evidence="R2:pairs.jsonl" if links[uid] else "R3:metadata.jsonl",
            )
        )
    sample = select(math, 100, "math")
    export(out / "prior_review.jsonl", ledger)
    export(out / "external_pairs.jsonl", outside)
    write(out / "math_development.json", [r["uid"] for r in sample])
    write(
        out / "R11.json",
        dict(
            ids=len(ledger),
            by_reason=types,
            route=Counter(x["route"] for x in ledger),
            single_pair_risk=single,
            holdout_signals=Counter(x["signal"] for x in outside),
            math_sample=len(sample),
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
