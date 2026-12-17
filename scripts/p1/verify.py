"""Independent standard-library reader. Fail closed even with python -O."""

import hashlib, json, unicodedata, csv, random, sys
from collections import Counter, defaultdict
from pathlib import Path


def require(ok: bool, reason: str):
    if not ok:
        raise ValueError(reason)


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def lines(file):
    with file.open(encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sample(kept, out: Path, count=400):
    """SRS without replacement within source × split strata."""
    strata = defaultdict(list)
    for k, q in kept.items():
        strata[(q["source"], q["split"])].append(k)
    if count < len(strata) or count > len(kept):
        raise ValueError("insufficient sample")
    quota = {s: 1 for s in strata}
    for _ in range(count - len(strata)):
        s = max(
            sorted(strata),
            key=lambda k: (
                count * len(strata[k]) / len(kept) - quota[k]
                if quota[k] < len(strata[k])
                else -float("inf")
            ),
        )
        quota[s] += 1
    rng = random.Random(20261217)
    with (out / "human_review.csv").open("w", newline="", encoding="utf8") as stream:
        w = csv.writer(stream)
        w.writerow(
            "query_id source split N_h n_h inclusion_probability context_ok question_clear gold_ok grading_ok reviewer verdict notes".split()
        )
        for (src, split), ids in sorted(strata.items()):
            n = quota[src, split]
            for uid in rng.sample(sorted(ids), n):
                w.writerow([uid, src, split, len(ids), n, n / len(ids)] + [""] * 7)
    with (out / "human_review.csv").open(encoding="utf8") as stream:
        data = list(csv.DictReader(stream))
    require(len(data) == len({r["query_id"] for r in data}) == count, "sample IDs")
    require(
        abs(sum(1 / float(r["inclusion_probability"]) for r in data) - len(kept))
        < 1e-5,
        "weights",
    )


def verify(out: Path):
    base = Path("data/balanced")
    for f, m in read_json(Path("reports/ducpc/manifest.json"))["files"].items():
        require(sha(base / f) == m["sha256"], f)
    raw = {}
    for split in ("train", "validation", "test"):
        for r in lines(base / (split + ".jsonl")):
            require(r["split"] == split and r["id"] not in raw, "source ID")
            raw[r["id"]] = r
    blocked = set()
    for pair in lines(out / "pairs.jsonl"):
        if pair["action"] == "REVIEW":
            blocked.update([pair["left"], pair["right"]])
    kept = {}
    prompts = set()
    groups = {}
    held = set()
    for q in lines(out / "queries.jsonl"):
        uid = q["query_id"]
        r = raw[uid]
        p = q["prompt"]
        a = q["reference_answer"]
        opts = q["choices"]
        i = q["answer_index"]
        require(uid not in kept and uid not in blocked and not q["flags"], uid)
        require(
            p.strip()
            and a.strip()
            and q["source_repo"]
            and q["source"]
            and q["evaluator_id"],
            uid,
        )
        require(
            [p, a, opts, i, q["split"], q["domain"]]
            == [
                r[k]
                for k in (
                    "prompt",
                    "answer_text",
                    "choices",
                    "answer_index",
                    "split",
                    "domain",
                )
            ],
            uid,
        )
        require(
            groups.setdefault(q["canonical_group_id"], q["split"]) == q["split"], uid
        )
        text = " ".join(unicodedata.normalize("NFKC", p).split())
        require(text not in prompts, uid)
        prompts.add(text)
        if opts:
            require(
                type(i) == int
                and 0 <= i < len(opts) <= 10
                and opts[i] == a
                and len(set(opts)) == len(opts),
                uid,
            )
        else:
            require(i is None, uid)
        kept[uid] = q
    for r in lines(out / "review.jsonl"):
        uid = r["query_id"]
        require(uid not in held and r["flags"], uid)
        held.add(uid)
    require(not (held & kept.keys()) and held | kept.keys() == raw.keys(), "partition")
    pilot = read_json(out / "pilot.json")
    ids = pilot["ids"]
    probe = pilot["probe_order"]
    require(
        len(ids) == 150 and len(probe) == 100 and len(set(ids + probe)) == 250,
        "budgets",
    )
    require(all(kept[k]["split"] == "train" for k in ids + probe), "train only")
    require(
        sorted(Counter(kept[k]["domain"] for k in ids).values()) == [30] * 5, "strata"
    )
    requests = list(lines(out / "pilot_requests.jsonl"))
    require([r["query_id"] for r in requests] == ids, "request IDs")
    for x in requests:
        r = raw[x["query_id"]]
        body = r["prompt"]
        for j, opt in enumerate(r["choices"] or []):
            body += "\n" + chr(65 + j) + ". " + opt
        require(
            set(x) == {"query_id", "input"}
            and x["input"].rsplit("\n", 1)[0] == body
            and x["input"].rsplit("\n", 1)[1]
            in {
                "Return only the letter of your final choice.",
                "Return only yes, no or maybe.",
                "Return only the final number in the requested units, without the unit label.",
                "Return only the final answer as an integer, decimal or fraction.",
            },
            "input isolation",
        )
    matrix = read_json(out / "mock/matrix.json")
    seen = set()
    for rec in lines(out / "mock/results.jsonl"):
        key = rec["query_id"], rec["model_id"]
        require(
            key not in seen
            and rec["mock"]
            and key[0] in ids
            and key[1] in ("oracle_mock", "fault_mock"),
            "mock",
        )
        require(
            matrix[key[0]][key[1]] is rec["passed"]
            and (rec["status"] == "ok") == isinstance(rec["passed"], bool),
            "score",
        )
        seen.add(key)
    require(len(seen) == 2 * len(ids), "incomplete")
    sample(kept, out)
    report = dict(
        total=len(raw),
        keep=len(kept),
        review=len(held),
        modified=0,
        added=0,
        deleted=0,
        pilot=len(ids),
        mock=len(seen),
        review_prepared=400,
        human_reviews=None,
        seed=20261217,
        by_domain=Counter(q["domain"] for q in kept.values()),
        by_method=Counter(q["evaluator_id"] for q in kept.values()),
    )
    (out / "audit_after.json").write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n"
    )
    hashes = {
        str(p.relative_to(out)): sha(p)
        for p in sorted(out.rglob("*"))
        if p.is_file() and p != out / "checksums.json"
    }
    (out / "checksums.json").write_text(
        json.dumps(hashes, sort_keys=True, indent=2) + "\n"
    )
    print(report)


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
