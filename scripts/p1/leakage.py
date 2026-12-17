"""Train-only controls, exact and template indices, sparse Jaccard prefix join."""

from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from math import ceil
import json, re, unicodedata, hashlib, random
from scripts.audit_ducpc import audit
from scripts.screen_training import rows

BASE = Path("data/balanced")
REV = "ff9a99e109b97d08046e4efb410694e3b25dd112"
LEVELS = (0.5, 0.6, 0.7, 0.8, 0.9)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n",
        encoding="utf8",
    )


def export(path, items):
    with path.open("w", encoding="utf8") as stream:
        for item in items:
            print(json.dumps(item, ensure_ascii=False, sort_keys=True), file=stream)


def originals():
    audit(BASE)
    return [
        r for s in ("train", "validation", "test") for r in rows(BASE / (s + ".jsonl"))
    ]


def norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).split())


def template(text):
    masked = re.sub(
        r"\d+(?:\.\d+)?|\b[A-Za-z]\b|(?<!^)\b[A-Z][a-z]+\b", "#", norm(text)
    )
    return masked.lower()


def features(text):
    tokens = re.findall(r"\w+|[^\s\w]", norm(text).lower())
    return set(zip(tokens, tokens[1:])) or {tuple(tokens)}


def controls(data):
    """Proxy detection task only. Calibrate before reading split pairs."""
    train = [
        r["prompt"]
        for r in data
        if r["split"] == "train" and len(r["prompt"].split()) >= 8
    ]
    sample = random.Random(42).sample(train, min(300, len(train)))

    def score(a, b):
        x, y = features(a), features(b)
        return len(x & y) / len(x | y)

    pos = []
    neg = []
    for i, q in enumerate(sample):
        words = q.split()
        pos.append(score(q, "Please answer: " + " ".join(words) + " ?"))
        neg.append(score(q, sample[i - 1]))
    stats = [
        dict(
            t=t,
            tp=sum(s >= t for s in pos),
            fn=sum(s < t for s in pos),
            fp=sum(s >= t for s in neg),
            tn=sum(s < t for s in neg),
        )
        for t in LEVELS
    ]
    return stats, max(stats, key=lambda x: (x["tp"] - x["fp"], x["t"]))["t"]


def candidates(sets):
    """Complete prefix filter at LEVELS[0]. Common features sorted last."""
    freq = Counter(f for s in sets for f in s)
    index = defaultdict(list)
    for i in sorted(range(len(sets)), key=lambda j: len(sets[j])):
        a = sets[i]
        minimum = ceil(len(a) * LEVELS[0])
        prefix = sorted(a, key=lambda f: (freq[f], f))[: len(a) - minimum + 1]
        seen = set()
        for f in prefix:
            for j in reversed(index[f]):
                b = sets[j]
                if len(b) < minimum:
                    break
                if j in seen:
                    continue
                seen.add(j)
                overlap = len(a & b)
                score = overlap / (len(a) + len(b) - overlap)
                if score >= LEVELS[0]:
                    yield min(i, j), max(i, j), score
            index[f].append(i)


def detect(data, external, out: Path):
    stats, cut = controls(data)
    n = len(data)
    allrows = data + external
    exact = defaultdict(list)
    templates = defaultdict(list)
    pairs = {}
    for i, r in enumerate(allrows):
        exact[norm(r["prompt"])].append(i)
        templates[template(r["prompt"])].append(i)

    def add(i, j, tag):
        if i < n:
            pairs.setdefault((i, j), set()).add(tag)

    for table, tag in [(exact, "normalized"), (templates, "template")]:
        for bucket in table.values():
            for i, j in combinations(bucket, 2):
                add(i, j, tag)
    scores = {}
    for i, j, s in candidates([features(r["prompt"]) for r in allrows]):
        if i < n:
            scores[i, j] = s
            add(i, j, "near" if s >= cut else "boundary")
    groups = {}
    queue = []
    conflicts = []
    pending = set()
    counts = Counter()
    for (i, j), tags in sorted(pairs.items()):
        a, b = allrows[i], allrows[j]
        if "normalized" in tags and j < n:
            x, y = [list(map(norm, r.get("choices") or [])) for r in (a, b)]
            if sorted(x) != sorted(y):
                tags.add("different_options")
            elif x != y:
                tags.add("permutation")
            if norm(a["answer_text"]) != norm(b["answer_text"]):
                tags.add("check_gold")
                conflicts.append([a["id"], b["id"]])
            if a["prompt"] == b["prompt"] and sorted(x) == sorted(y):
                groups[b["id"]] = groups.get(a["id"], a["id"])
        review = tags != {"boundary"}
        key = a["split"] + "/" + b["split"]
        if review:
            counts[key] += 1
            pending.add(a["id"])
            if j < n:
                pending.add(b["id"])
        queue.append(
            dict(
                left=a["id"],
                right=b["id"],
                splits=key,
                tags=sorted(tags),
                score=round(scores.get((i, j), 0), 6) if (i, j) in scores else None,
                action="REVIEW" if review else "LOG",
            )
        )
    export(out / "pairs.jsonl", queue)
    write(out / "conflicts.json", conflicts)
    write(out / "groups.json", groups)
    write(out / "pending.json", sorted(pending))
    return dict(
        controls=stats,
        threshold=cut,
        review_pairs=counts,
        pending=len(pending),
        gold_conflicts=len(conflicts),
        normalized=sum("normalized" in t for t in pairs.values()),
        template=sum("template" in t for t in pairs.values()),
        sensitivity={str(t): sum(s >= t for s in scores.values()) for t in LEVELS},
        logged=len(queue),
        closest=[
            (p["left"], p["right"], p["score"])
            for p in sorted(
                (
                    p
                    for p in queue
                    if p["score"] is not None and p["splits"] == "train/train"
                ),
                key=lambda p: abs(p["score"] - cut),
            )[:8]
        ],
    )


def run(out: Path, small=False):
    out.mkdir(exist_ok=True, parents=True)
    data = originals()
    ext = []
    checks = {}
    for name in ("full", "sub_10", "robustness"):
        path = Path("data/holdouts") / f"ir-{name}.parquet"
        if not path.exists():
            checks[name] = "NOT VERIFIED"
            continue
        import pyarrow.parquet as pq

        questions = pq.read_table(path, columns=["Question"]).column(0).to_pylist()
        usable = {
            i: q for i, q in enumerate(questions) if isinstance(q, str) and q.strip()
        }
        if not usable:
            raise ValueError(name)
        checks[name] = dict(
            rows=len(questions), usable=len(usable), sha256=digest(path)
        )
        ext.extend(
            dict(id=f"ra:{name}:{i}", split=name, prompt=q) for i, q in usable.items()
        )
    summary = detect(data[:300] if small else data, ext[:100] if small else ext, out)
    write(out / "R2.json", dict(summary, routerarena=checks, revision=REV))


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]), "--small" in sys.argv)
