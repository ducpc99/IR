"""Compare nested operational constraints without altering the input splits."""

import json, random, sys
from collections import Counter, defaultdict
from pathlib import Path
from scripts.p1.leakage import originals, write
from scripts.screen_training import rows


def stratify(items: list, keys: tuple, seed=42) -> list:
    """Equal allocation across observed strata until each pool runs out."""
    bins = defaultdict(list)
    for row in items:
        bins[tuple(row[k] for k in keys)].append(row)
    rng = random.Random(seed)
    for group in bins.values():
        rng.shuffle(group)
    result = []
    while bins:
        order = sorted(bins)
        rng.shuffle(order)
        for key in order:
            result.append(bins[key].pop())
            if not bins[key]:
                del bins[key]
    return result


def compare(meta: list) -> dict:
    groups = defaultdict(list)
    for m in meta:
        if not m["flags"]:
            groups[m["split"], m["original_domain"]].append(m)
    plans = {"A": meta, "B": [], "C": []}
    for name in ("B", "C"):
        for split in sorted(set(m["split"] for m in meta)):
            subsets = []
            for d in sorted(set(m["original_domain"] for m in meta)):
                pool = groups[split, d]
                if name == "C":
                    pool = [
                        r
                        for r in pool
                        if r["task_type"] in {"number", "label", "choice"}
                    ]
                subsets.append(
                    stratify(
                        pool,
                        (
                            ("task_type",)
                            if name == "B"
                            else ("task_type", "dataset_source")
                        ),
                    )
                )
            size = min(map(len, subsets))
            for s in subsets:
                plans[name].extend(s[:size])
    return plans


def metrics(meta):
    def cross(*fields):
        return Counter("/".join(str(m[k]) for k in fields) for m in meta)

    d = "original_domain"
    s = "dataset_source"
    tables = {
        "_".join(keys): cross(*keys)
        for keys in [
            (d, s),
            (d, "task_type"),
            (d, "difficulty"),
            (d, "answer_type"),
            (d, "char_band"),
            (d, "number_of_choices"),
            (s, "number_of_choices", "position"),
            ("split", s),
            ("split", "task_type"),
        ]
    }
    n = len(meta)
    return dict(
        n=n,
        sources=len(cross(s)),
        mcq=sum(bool(m["number_of_choices"]) for m in meta),
        input_chars=sum(m["chars"] for m in meta),
        source_hhi=round(sum((v / n) ** 2 for v in cross(s).values()), 6),
        tables=tables,
    )


def run(out: Path, small=False):
    meta = list(rows(out / "metadata.jsonl"))
    data = originals()
    if small:
        data = data[:300]
    for r, m in zip(data, meta, strict=True):
        if r["id"] != m["query_id"]:
            raise ValueError("alignment")
        n = len(r["prompt"]) + sum(map(len, r["choices"] or []))
        m.update(
            chars=n,
            char_band="short" if n < 250 else "medium" if n < 1000 else "long",
            position=chr(65 + r["answer_index"]) if r["choices"] else None,
        )
    plans = compare(meta)
    result = {}
    for name, records in plans.items():
        result[name] = metrics(records)
        (out / f"plan_{name}.txt").write_text(
            "".join(m["query_id"] + "\n" for m in records)
        )
    write(out / "distributions.json", result)
    write(
        out / "R4.json",
        {k: {a: b for a, b in v.items() if a != "tables"} for k, v in result.items()},
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--small" in sys.argv)
