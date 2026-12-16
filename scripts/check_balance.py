"""Check exported splits against each other and the locally pinned evaluation inputs."""
import argparse
import json
from collections import Counter
from pathlib import Path

from .balance_dataset import DOMAINS, FIELDS, protected_index
from .screen_training import Index, questions, rows


def source_from_id(record_id):
    """Reviewed IDs start with the dataset key. OpenSciReasoning uses osr:<subject>:<id>."""
    key, _, rest = record_id.partition(":")
    return "osr_" + rest.partition(":")[0] if key == "osr" else key


def audit(folder):
    report = json.loads((folder / "distribution.json").read_text(encoding="utf-8"))
    quota = report["per_domain"]
    protected, seen = protected_index(), Index()
    ids, totals = set(), Counter()
    sources = Counter()
    for split, factor in (("train", 8), ("validation", 1), ("test", 1)):
        counts = Counter()
        for r in rows(folder / f"{split}.jsonl"):
            texts = questions(r)
            if (not texts or r["id"] in ids or r["source_split"] != "train"
                    or r["split"] != split or not r["answer_text"].strip()
                    or protected.match(texts) or seen.match(texts)):
                raise ValueError(f"Invalid, overlapping or repeated input {r['id']}")
            if r["choices"]:
                i = r["answer_index"]
                if not isinstance(i, int) or not 0 <= i < len(r["choices"]) or r["choices"][i] != r["answer_text"]:
                    raise ValueError(f"Inconsistent MCQ {r['id']}")
            if set(r) != {*FIELDS, "source_split", "split"}:
                raise ValueError(f"Unexpected fields in {r['id']}")
            seen.add(texts)
            ids.add(r["id"])
            counts[r["domain"]] += 1
            sources[source_from_id(r["id"])] += 1
            totals[split] += 1
        if (counts != {d: quota * factor // 10 for d in DOMAINS}
                or report["splits"][split] != dict(total=totals[split], by_domain=counts)):
            raise ValueError(f"Unbalanced split {split}")
    if sources != report["by_dataset"]:
        raise ValueError("Source totals changed")
    return dict(unique_ids=len(ids), splits=totals, by_dataset=sources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, default=Path("data/balanced"), nargs="?")
    print(json.dumps(audit(parser.parse_args().folder), indent=2))
