"""Screen merged training candidates against evaluation sets. Run with python -m scripts.screen_training."""
import argparse
import gzip
import hashlib
import json
import re
import tempfile
from collections import Counter
from pathlib import Path

from .normalizer import clean_text


def rows(path):
    if path.suffix == ".parquet":
        from pyarrow.parquet import ParquetFile
        for batch in ParquetFile(path).iter_batches(batch_size=512):
            yield from batch.to_pylist()
    else:
        if path.suffix == ".jsonl" and not path.exists():
            compressed = path.with_suffix(".jsonl.gz")
            if compressed.is_file():
                path = compressed
        reader = gzip.open if path.suffix == ".gz" else open
        with reader(path, "rt", encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    yield json.loads(line)


def training(row):
    source = f"{row.get('repo_id', '')} {row.get('dataset', '')}"
    return (str(row.get("split")).lower() == "train"
            and row.get("dataset") not in {"gsm_hard", "aime_2022_2025", "aime_2024", "aime_2025"}
            and not re.search(r"router[\W_]*arena", source, re.I))


def questions(row):
    # Also index bare questions when the normalized prompt includes context.
    values = [row.get("prompt"), row.get("question"), row.get("Question")]
    meta = row.get("metadata")
    if isinstance(meta, dict) and not meta.get("Body") and not meta.get("narrative"):
        values.extend([meta.get("question"), meta.get("Question")])
    return {tuple(re.findall(r"\w+|[^\w\s]", clean_text(v).casefold()))
            for v in values if isinstance(v, str) and clean_text(v)}


def digest(tokens):
    return hashlib.blake2b(" ".join(tokens).encode(), digest_size=16).digest()


def grams(tokens):
    for i in range(len(tokens) - 12):
        yield digest(tokens[i:i+13])


class Index:
    def __init__(self):
        self.exact = set()
        self.fragments = set()

    def add(self, texts):
        for tokens in texts:
            self.exact.add(digest(tokens))
            self.fragments.update(grams(tokens))

    def match(self, texts):
        if any(digest(t) in self.exact for t in texts):
            return "exact"
        if any(g in self.fragments for t in texts for g in grams(t)):
            return "shared_13gram"
        return None


def screen(merged, holdouts):
    if not holdouts:
        raise ValueError("Provide at least one external holdout")
    protected, accepted = Index(), Index()
    coverage = {}
    for path in [*holdouts, merged]:
        indexed = empty = 0
        for row in rows(path):
            if path == merged and training(row):
                continue
            texts = questions(row)
            if not texts:
                empty += 1
                continue
            protected.add(texts)
            indexed += 1
        if path != merged and not indexed:
            raise ValueError(f"No usable questions in {path}")
        coverage[str(path)] = dict(indexed=indexed, empty=empty)

    counts = Counter()
    with tempfile.TemporaryDirectory(dir=merged.parent) as tmp:
        output = Path(tmp) / "train_candidates.jsonl"
        log = Path(tmp) / "screened_out.jsonl"
        with output.open("w", encoding="utf-8") as out, log.open("w", encoding="utf-8") as rejected:
            for row in rows(merged):
                if not training(row):
                    counts["protected"] += 1
                    continue
                texts = questions(row)
                reason = None
                if not texts or not row.get("prompt"):
                    reason = "no_prompt"
                elif "[asy]" in row["prompt"].lower():
                    reason = "embedded_diagram"
                elif row.get("dataset") == "medmcqa" and row.get("metadata", {}).get("choice_type") == "multi":
                    reason = "multi_requires_review"
                elif row.get("answer_status") != "ok" or not row.get("answer_text"):
                    reason = "no_reference"
                else:
                    for category, index in (("holdout", protected), ("train", accepted)):
                        match = index.match(texts)
                        if match:
                            reason = f"{category}_{match}"
                            break
                if reason:
                    rejected.write(json.dumps(dict(id=row.get("id"), reason=reason)) + "\n")
                    counts[reason] += 1
                    continue
                accepted.add(texts)
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                counts["accepted"] += 1
        report = dict(coverage=coverage, counts=dict(counts))
        summary = Path(tmp) / "screening_report.json"
        summary.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        for path in (log, summary, output):
            path.replace(merged.parent / path.name)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("merged", type=Path)
    parser.add_argument("--holdout", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    print(json.dumps(screen(args.merged, args.holdout), indent=2))
