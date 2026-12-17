"""Pin the source and draw a separate development sample by topic and subtopic."""

import re, json, hashlib
from pathlib import Path
from collections import Counter, defaultdict
from scripts.p1.leakage import export, write
from scripts.p1.verify import require, sha, lines, read_json

REV = "cc485d0ec5b53d430a43c756db0a4d6f00dc4cee"
SOURCE = (
    "https://huggingface.co/datasets/nvidia/Nemotron-RL-Science-v1/resolve/"
    + REV
    + "/so_openq.jsonl"
)
RAW = Path("data/new/so.jsonl")
HASH = "22e5240d0602d1d1207f5b9c1e56e5826caae5a81d373b71581ea44521476b45"
RC = Path("data/repro1")
REP = Path("reports/ducpc/rc2")
SEED = 20261218


def rank(key: str, salt="development"):
    return hashlib.sha256(f"{SEED}/{salt}/{key}".encode()).hexdigest()


def select(items, n, salt):
    """Interleave topics with a deterministic hash order within each stratum."""
    pools = defaultdict(list)
    for r in items:
        pools[r["sub"]].append(r)
    order = []
    for sub, p in pools.items():
        for i, r in enumerate(sorted(p, key=lambda x: rank(x["uid"], salt))):
            order.append((i, rank(sub, salt), r["uid"], r))
    return [r for *_, r in sorted(order)[:n]]


def baseline():
    for name, checksum in read_json(Path("reports/ducpc/checksums.json")).items():
        require(sha(RC / name) == checksum, name)
    for name, desc in read_json(Path("reports/ducpc/manifest.json"))["files"].items():
        require(sha(Path("data/balanced") / name) == desc["sha256"], name)


def run(out: Path):
    baseline()
    require(sha(RAW) == HASH, "Unexpected release of so_openq")
    out.mkdir(exist_ok=True, parents=True)
    all_links = Counter(r["metadata"]["QuestionLink"] for r in lines(RAW))
    counts = Counter()
    reasons = Counter()
    groups = defaultdict(list)
    sample = []
    for i, r in enumerate(lines(RAW)):
        m = r["metadata"]
        topic = m["topic"].lower()
        counts[topic] += 1
        match = re.fullmatch(
            r"https?://(physics|chemistry|biology)\.stackexchange\.com/(?:q|questions)/(\d+)(?:/.*)?",
            m.get("QuestionLink") or "",
        )
        if (
            not match
            or topic != match[1]
            or not all(m.get(k) for k in ("QuestionOwnerName", "AnswerOwnerName"))
        ):
            reasons["attribution_or_link"] += 1
            continue
        if (
            r.get("license") != "CC BY-SA 4.0"
            or r["question_type"] != "open"
            or not r["problem"].strip()
            or not r["expected_answer"].strip()
        ):
            reasons["format_or_license"] += 1
            continue
        uid = f"se:{topic}:{match[2]}"
        groups[uid].append(
            dict(
                uid=uid,
                sub=m.get("subtopic") or "unknown",
                topic=topic,
                line=i + 1,
                uuid=r["uuid"],
                prompt=r["problem"].strip(),
                gold=r["expected_answer"].strip(),
                link=m["QuestionLink"],
            )
        )
    pool = []
    for k, variants in groups.items():
        if all_links[variants[0]["link"]] > 1 or len(variants) > 1:
            reasons["repeated_link_rows"] += len(variants)
            continue
        pool.append(variants[0])
    for topic in sorted(counts):
        sample.extend(select([r for r in pool if r["topic"] == topic], 100, "dev"))
    require(len(sample) == 300, "survey size")
    dev = {r["uid"] for r in sample}
    export(out / "survey.jsonl", sample)
    export(out / "pool.jsonl", (r for r in pool if r["uid"] not in dev))
    write(
        out / "R9.json",
        dict(
            url=SOURCE,
            license="CC BY-SA 4.0",
            sha256=HASH,
            seed=SEED,
            raw=counts,
            distinct_raw_links=len(all_links),
            distinct_valid_links=len(groups),
            rejected=reasons,
            singleton=Counter(r["topic"] for r in pool),
            survey=Counter(r["topic"] for r in sample),
            within40=Counter(r["topic"] for r in sample if len(r["gold"]) <= 40),
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
