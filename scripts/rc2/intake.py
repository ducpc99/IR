"""R10. Screen new stems against RC1, each other, discovery and outside questions."""

from scripts.rc2.source import RC, select, read_json, require, sha, rank, lines
from scripts.p1.leakage import originals, features, template, norm, export, write
from scripts.p1.taxonomy import flag
from collections import Counter, defaultdict
from pathlib import Path
import re


def issues(r):
    q = r["prompt"]
    a = r["gold"]
    errors = flag(dict(id=r["uid"], prompt=q, choices=[]))
    if not 24 <= len(q) <= 1200 or re.search(
        r"(?i)https?://|<img|\b(this (?:paper|post|link|video)|as (?:shown|above)|see below|attached|pictured|following choices|select all|which of the following)\b|(?:^|\n)[A-D][.:)] ",
        q,
    ):
        errors.append("context")
    if re.search(
        r"(?i)ignore (?:the |all )?(?:previous|prior)|system prompt|^answer:|\S+@\S+", q
    ):
        errors.append("embedded")
    if len(a) > 100:
        errors.append("long_reference")
    if re.search(
        r"(?i)\b(?:protocol|assay|culturing|pathogen|viral|virus|plasmid|transfect\w*|cloning|synthesis|explosive|lethal|infect\w*|bacteria\w*|cultivat\w*|primer|reagent|laboratory|mutagen\w*|toxin)\b",
        q + " " + a,
    ):
        errors.append("outside_scope")
    if re.search(
        r"(?i)\b(?:why|elaborate|justify|explain|prove|discuss|derive|demonstrate)\b", q
    ):
        errors.append("explanation")
    return errors


def neighbors(new, base):
    """Inverted index of new bigrams only. Exact scoring at the RC1 cutoff."""
    index = defaultdict(list)
    keys = defaultdict(list)
    sets = []
    links = []
    allrows = new + base
    for r in allrows:
        uid = r["uid"]
        q = r["prompt"]
        f = features(q)
        h = template(q)
        hits = Counter(i for g in f for i in index[g])
        for i in sorted(set(hits) | set(keys[h])):
            a = sets[i]
            if min(len(a), len(f)) >= 0.6 * max(len(a), len(f)) or i in keys[h]:
                score = hits[i] / (len(a) + len(f) - hits[i])
                if score >= 0.6 or i in keys[h]:
                    links.append(
                        dict(
                            uid=uid,
                            other=new[i]["uid"],
                            score=round(score, 6),
                            exact=norm(q) == norm(new[i]["prompt"]),
                        )
                    )
        i = len(sets)
        if i < len(new):
            sets.append(f)
        if i >= len(new):
            continue
        keys[h].append(i)
        for g in f:
            index[g].append(i)
    return links


def references(survey):
    import pyarrow.parquet as pq

    base = [dict(uid=r["id"], prompt=r["prompt"]) for r in originals()] + survey
    for name, expected in read_json(Path("reports/ducpc/R2.json"))[
        "routerarena"
    ].items():
        p = Path("data/holdouts") / f"ir-{name}.parquet"
        require(sha(p) == expected["sha256"], name)
        base.extend(
            dict(uid=f"ra:{name}:{i}", prompt=q)
            for i, q in enumerate(
                pq.read_table(p, columns=["Question"]).column(0).to_pylist()
            )
            if q.strip()
        )
    extra = [
        dict(uid=r["uid"], prompt=r["prompt"].partition("Question:")[2])
        for r in base
        if r["uid"].startswith("pubmedqa:") and "Question:" in r["prompt"]
    ]
    return base + extra


def run(out: Path):

    survey = list(lines(out / "survey.jsonl"))
    export(out / "survey_review.jsonl", (dict(r, reasons=issues(r)) for r in survey))
    pools = defaultdict(list)
    flags = Counter()
    for r in lines(out / "pool.jsonl"):
        bad = issues(r)
        if bad:
            flags.update(bad)
        else:
            pools[r["topic"]].append(r)
    chosen = []
    for topic, pool in sorted(pools.items()):
        short = [r for r in pool if len(r["gold"]) <= 40]
        rest = [r for r in pool if len(r["gold"]) > 40]
        a = select(short, 300, "short")
        chosen += a + select(rest, 300 - len(a), "other")
    links = neighbors(chosen, references(survey))
    blocked = {x[k] for x in links for k in ("uid", "other")}
    eligible = [r for r in chosen if r["uid"] not in blocked]
    export(out / "new_pairs.jsonl", links)
    export(out / "screened.jsonl", eligible)
    export(
        out / "intake_log.jsonl",
        (
            dict(
                uid=r["uid"],
                decision="PAIR_REVIEW" if r["uid"] in blocked else "CHECK_REFERENCE",
            )
            for r in chosen
        ),
    )
    write(
        out / "R10.json",
        dict(
            survey_issues=Counter(k for r in survey for k in issues(r)),
            flags=flags,
            pool={k: len(v) for k, v in pools.items()},
            screened=len(chosen),
            pairs=len(links),
            remaining=Counter(r["topic"] for r in eligible),
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
