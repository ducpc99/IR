"""R13. Supplement only as an overlay. Never edit the RC1 partitions."""

from pathlib import Path
from collections import Counter, defaultdict
from scripts.rc2.source import RC, lines, require, select, write, export
from scripts.rc2.intake import neighbors, references, issues
from scripts.rc2.grading import evaluate, kind_of


def domain(r):
    return "chemistry_stem" if r["topic"] == "chemistry" else r["topic"]


def run(out: Path):
    initial = list(lines(out / "typed.jsonl"))
    seen = {r["uid"] for r in lines(out / "intake_log.jsonl")}
    ready = [r for r in initial if r["method"] != "rubric"]
    counts = Counter(r["topic"] for r in ready)
    pools = defaultdict(list)
    for r in lines(out / "pool.jsonl"):
        if r["uid"] in seen or issues(r):
            continue
        method = kind_of(r)
        if method != "rubric" and evaluate(r["gold"], r["gold"], method) == (
            "ok",
            True,
        ):
            pools[r["topic"]].append(dict(r, method=method))
    extra = [
        r
        for t, p in sorted(pools.items())
        for r in select(p, 300 - counts[t], "expansion")
    ]
    links = neighbors(extra, references(list(lines(out / "survey.jsonl"))) + initial)
    blocked = {x[k] for x in links for k in ("uid", "other")}
    new = ready + [r for r in extra if r["uid"] not in blocked]
    export(out / "expansion_pairs.jsonl", links)
    export(out / "supplement.jsonl", new)
    prior = list(lines(RC / "queries.jsonl"))
    restored = list(lines(out / "restored.jsonl"))
    rec = {r["uid"]: r for r in restored}
    log = []

    def add(uid, action, method, reason):
        log.append(
            dict(
                uid=uid,
                action=action,
                method=method,
                reason=reason,
                reviewer=None,
                version="RC2",
                verified=False,
            )
        )

    for r in prior:
        add(r["query_id"], "retain", r["evaluator_id"], "RC1")
    for r in lines(out / "prior_review.jsonl"):
        uid = r["uid"]
        add(
            uid,
            "restore_candidate" if uid in rec else "hold",
            rec.get(uid, {}).get("method"),
            r["route"],
        )
    ids = {r["uid"] for r in new}
    for r in initial + extra:
        add(
            r["uid"],
            "new_candidate" if r["uid"] in ids else "hold_new",
            r["method"],
            "pair" if r["uid"] in blocked else r["method"],
        )
    require(len(log) == len({r["uid"] for r in log}), "id collision")
    export(out / "ledger.jsonl", log)
    before = Counter(r["domain"] for r in prior)
    mcq = Counter(r["domain"] for r in prior if r["choices"])
    after = (
        before
        + Counter(domain(r) for r in new)
        + Counter(r["domain"] for r in restored)
    )
    final = mcq + Counter(r["domain"] for r in restored if r["method"] == "choice")
    write(
        out / "R13.json",
        dict(
            before=before,
            after=after,
            mcq_before=mcq,
            mcq_after=final,
            total=after.total(),
            actions=Counter(r["action"] for r in log),
            extra=len(extra),
            links=len(links),
            additional_pool={t: len(p) for t, p in pools.items()},
            added=Counter(domain(r) for r in new),
            methods=Counter(r["topic"] + "/" + r["method"] for r in new),
            verified_new=0,
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
