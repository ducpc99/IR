"""R21. Report every denominator separately and preserve the original labels."""

from pathlib import Path
from collections import Counter, defaultdict
from scripts.rc3.leakage import candidates, read_json, write, lines, BASE
from scripts.check_balance import source_from_id


def screen(out: Path):
    held = {r["uid"]: list(r["flags"]) for r in lines(out / "leakage_review.jsonl")}
    dev = set(read_json(BASE / "math_development.json")) | {"se:physics:543416"}
    for k in dev & held.keys():
        held[k].append("development_only")
    return held


def describe(rows):
    tables = defaultdict(Counter)
    domains = Counter()
    mcq = Counter()
    for q in rows:
        d = q["domain"]
        domains[d] += 1
        src = source_from_id(q["uid"]) if q["origin"] == "restore" else q["source"]
        tables["domain_method"][d + "/" + q["method"]] += 1
        tables["domain_source"][d + "/" + src] += 1
        tables["split_method"][q["split"] + "/" + q["method"]] += 1
        length = len(q["prompt"])
        band = "0-99" if length < 100 else "100-499" if length < 500 else "500+"
        tables["stem_characters"][d + "/" + band] += 1
        if q["choices"]:
            mcq[d] += 1
            tables["position"][f"{src}/{len(q['choices'])}/{q['answer_index']+1}"] += 1
    return dict(
        n=domains.total(),
        domains=domains,
        mcq=mcq.total(),
        by_domain=mcq,
        tables=tables,
        observed_ungraded_fraction=None,
    )


def run(out: Path):
    held = screen(out)
    rows = list(candidates())
    views = {
        "rc1": [q for q in rows if q["origin"] == "rc1"],
        "with_restorations": [q for q in rows if q["origin"] != "supplement"],
        "rc2": rows,
        "rc3_technical": [q for q in rows if not held[q["uid"]]],
        "approved": [],
    }
    stats = {k: describe(v) for k, v in views.items()}
    write(out / "distribution_diff.json", stats)
    write(
        out / "R21.json",
        {k: {a: b for a, b in v.items() if a != "tables"} for k, v in stats.items()},
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
