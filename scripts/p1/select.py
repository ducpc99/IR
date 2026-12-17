"""Build separate evaluation table and review queue, never send this table to LLMs."""

from collections import Counter
from pathlib import Path
import sys
from scripts.p1.leakage import export, write, originals
from scripts.p1.evaluation import reference, grade, render, REGISTRY, VERSION
from scripts.screen_training import rows


def build(out: Path, small=False):
    data = originals()
    meta = rows(out / "metadata.jsonl")
    kept = []
    held = []
    tags = Counter()
    available = Counter()
    for r, m in zip(data[:300] if small else data, meta, strict=True):
        if r["id"] != m["query_id"]:
            raise ValueError("order")
        kind = REGISTRY[m["dataset_source"]]
        try:
            gold = reference(r, kind)
        except NotImplementedError:
            m["flags"].append("requires_rubric_or_symbolic")
        except (ValueError, ZeroDivisionError):
            m["flags"].append("invalid_gold")
        else:
            available[kind] += 1
            m["evaluator_id"] = kind + "_" + VERSION
            text = chr(65 + gold) if kind == "choice" else str(gold)
            if grade(r, text)["passed"] is not True:
                raise ValueError(r["id"])
            render(r["prompt"], r["choices"], kind)
        if m["flags"]:
            tags.update(m["flags"])
            held.append(dict(m, validation_status="REVIEW"))
        else:
            kept.append(
                dict(
                    m,
                    validation_status="CANDIDATE",
                    domain=r["domain"],
                    source=m["dataset_source"],
                    prompt=r["prompt"],
                    choices=r["choices"],
                    reference_answer=r["answer_text"],
                    answer_index=r["answer_index"],
                )
            )
    export(out / "queries.jsonl", kept)
    export(out / "review.jsonl", held)
    write(
        out / "R5.json",
        dict(
            kept=len(kept),
            review=len(held),
            flags=tags,
            parseable=available,
            source=Counter(m["source"] for m in kept),
            domain=Counter(m["domain"] for m in kept),
            task=Counter(m["task_type"] for m in kept),
            split=Counter(m["split"] for m in kept),
        ),
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]), "--small" in sys.argv)
