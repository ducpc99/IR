"""Build a domain-balanced research sample from screened candidates and pinned HF train files."""
import argparse
import hashlib
import json
import random
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from .normalizer import clean_text
from .screen_training import Index, questions, rows, training

BASE = Path("data")
FIELDS = ("id", "domain", "prompt", "choices", "answer_index", "answer_text")
DOMAINS = ("math", "medicine", "physics", "biology", "chemistry_stem")
SCIENCE = {
    "physics": ("4f160acaaabc6ebae25fe0113918f20eca99de67", 19268),
    "biology": ("add8c0cc0584513e2f4bf4982a06f75461d30da9", 19685),
    "chemistry": ("d9cbe3bd11926ef81ca648b418bad8b73e031d63", 19134),
}
SOURCES = {
    "medquad.parquet": ("lavita/MedQuAD", "84ea67f83cec9692ad254eaa02c9731b24ecfe4c",
                        "data/train-00000-of-00001-e36383d177026d53.parquet"),
    "ncert0.parquet": ("vibhuiitj/Exercise-Synthetic-split-ncert-chapter-mapped_filtered_difficulty_scored",
                       "b81cf5c321127fa84d446f6f23ec44d6dd156c10", "data/train-00000-of-00005.parquet"),
    **{f"{key}.jsonl": (f"TerryJCZhang/OpenSciReasoning-{key.title()}-20K", rev, "data/train.jsonl")
       for key, (rev, _) in SCIENCE.items()},
}
PREFIX = "Solve the following problem. Make sure to put the answer (and only answer) inside \\boxed{}."
BAD = re.compile(r"(?i)\b(?:see|shown in|refer to|following|below) (?:the )?(?:figure|image|diagram)\b|"
                 r"(?:figure|diagram|image) (?:below|above|shown|provided)|[一-龥]|<image>|!\[.*?\]\(|\[asy\]|(?:^|\n)\s*(?:solution|correct answer|answer)\s*:")


def prepare(download):
    folder = BASE / "supplement"
    folder.mkdir(exist_ok=True)
    sources = {}
    for name, (repo, rev, remote) in SOURCES.items():
        path = folder / name
        url = f"https://huggingface.co/datasets/{repo}/resolve/{rev}/{remote}"
        if download and not path.exists():
            import requests
            tmp = path.with_suffix(".part")
            with requests.get(url, stream=True, timeout=120) as resp:
                resp.raise_for_status()
                with tmp.open("wb") as out:
                    for chunk in resp.iter_content(1024 * 1024):
                        out.write(chunk)
            tmp.replace(path)
        with path.open("rb") as stream:
            sources[name] = dict(url=url, sha256=hashlib.file_digest(stream, "sha256").hexdigest())
    return sources


def science_row(row, subject):
    label = row["expected_answer"]
    checks = row.get("source_verification") or {}
    if not all(isinstance(checks.get(k), dict) for k in ("A", "B")):
        return None
    if row["domain"].lower() != subject or not row["input"].startswith(PREFIX):
        return None
    if any(not checks[k].get("problem_valid") or not checks[k].get("in_scope")
           or checks[k].get("answer") != label for k in ("A", "B")):
        return None
    parts = re.split(r"(?m)^([A-J]):[ \t]+", row["input"][len(PREFIX):].strip())
    labels = "".join(parts[1::2])
    if len(labels) < 3 or labels != "ABCDEFGHIJ"[:len(labels)] or label not in list(labels):
        return None
    prompt = clean_text(parts[0])
    options = [clean_text(t) for t in parts[2::2]]
    if re.search(r"(?m)^\s*(?:[A-J][:.)]|\([A-J]\))\s", "\n".join(options)):
        return None
    if not all(options) or len(set(options)) != len(options) or BAD.search(row["input"]):
        return None
    idx = labels.index(label)
    return dict(id=f"osr:{subject}:{row['source_row_id']}", dataset=f"osr_{subject}",
                domain="chemistry_stem" if subject == "chemistry" else subject,
                prompt=prompt, choices=options, answer_index=idx, answer_text=options[idx])


def supplements(stats):
    folder = BASE / "supplement"
    for key, (_, expected) in SCIENCE.items():
        n = parsed = 0
        for n, row in enumerate(rows(folder / (key + ".jsonl")), 1):
            item = science_row(row, key)
            if item:
                parsed += 1
                yield item
        if n != expected:
            raise ValueError(f"Incomplete {key} file: {n} rows")
        stats[key] = dict(read=n, parsed=parsed)
    for r in rows(folder / "medquad.parquet"):
        if (r["question_type"] == "information" and r["answer"] and r["question"]
                and (r["question_focus"] or "").strip() and len(r["question"].strip()) >= 20):
            yield dict(id=f"medquad:{r['document_source']}:{r['question_id']}", dataset="medquad",
                       domain="medicine", prompt=clean_text(r["question"]), choices=None, answer_index=None,
                       answer_text=clean_text(r["answer"]))
    for r in rows(folder / "ncert0.parquet"):
        if (r["question"] and r["answer"]
                and r["ncert_chapter_uid"][:4] in {"iemh", "jemh", "kemh", "lemh"}):
            yield dict(id=f"ncert:{r['QA_uid']}", dataset="ncert", domain="math",
                       prompt=clean_text(r["question"]), answer_text=clean_text(r["answer"]),
                       choices=None, answer_index=None)


def protected_index():
    protected = Index()
    for path in [BASE / "holdouts" / f"ir-{k}.parquet" for k in ("full", "sub_10", "robustness")]:
        for r in rows(path):
            protected.add(questions(r))
    for r in rows(BASE / "reviewed/all_normalized.jsonl"):
        if not training(r):
            protected.add(questions(r))
    return protected


def interleave(pools, rng):
    """Rotate across available sources so large datasets cannot crowd out small ones."""
    active = list(pools.values())
    for pool in active:
        rng.shuffle(pool)
    while active:
        for pool in active:
            yield pool.pop()
        active = [pool for pool in active if pool]


def sample(rng, quota, report):
    protected = protected_index()
    pools = {domain: defaultdict(list) for domain in DOMAINS}
    for r in rows(BASE / "reviewed/train_candidates.jsonl"):
        if not training(r) or r["answer_status"] != "ok":
            raise ValueError(f"Invalid candidate {r['id']}")
        pools[r["domain"]][r["dataset"]].append({k: r[k] for k in (*FIELDS, "dataset")})
    for item in supplements(report["science"]):
        pools[item["domain"]][item["dataset"]].append(item)
    selected = Index()
    ids, templates = set(), set()
    for domain in DOMAINS:
        count = 0
        for item in interleave(pools[domain], rng):
            q = item["prompt"]
            template = re.sub(r"\d+", "#", " ".join(q.lower().split()))
            if (item["id"] in ids or template in templates or not item["answer_text"]
                    or len(q) < 12 or (item["dataset"] == "medmcqa" and len(q) < 20) or BAD.search(q)):
                report["excluded"]["format_or_template"] += 1
                continue
            texts = questions(item)
            overlap = protected.match(texts) or selected.match(texts)
            if overlap:
                report["excluded"][overlap] += 1
                continue
            selected.add(texts)
            ids.add(item["id"])
            templates.add(template)
            yield item
            count += 1
            if count == quota:
                break
        if count < quota:
            raise ValueError(f"Insufficient candidates for {domain}: {count}/{quota}")


def build(output, seed=42, quota=6000, download=False):
    if quota <= 0 or quota % 10:
        raise ValueError("Quota must be a positive multiple of 10")
    report = dict(seed=seed, per_domain=quota, sources=prepare(download), science={},
                  excluded=Counter(), splits={}, by_dataset=Counter())
    rng = random.Random(seed)
    buckets = defaultdict(list)
    for item in sample(rng, quota, report):
        buckets[item["domain"]].append({key: item[key] for key in FIELDS})
        report["by_dataset"][item["dataset"]] += 1
    splits = defaultdict(list)
    for bucket in buckets.values():
        rng.shuffle(bucket)
        for name, start, end in (("train", 0, 8), ("validation", 8, 9), ("test", 9, 10)):
            splits[name].extend(bucket[start * quota // 10:end * quota // 10])
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        for name, records in splits.items():
            rng.shuffle(records)
            counts = Counter()
            with (Path(tmp) / (name + ".jsonl")).open("w", encoding="utf-8") as stream:
                for r in records:
                    counts[r["domain"]] += 1
                    stream.write(json.dumps(dict(r, source_split="train", split=name), ensure_ascii=False) + "\n")
            report["splits"][name] = dict(total=len(records), by_domain=counts)
        (Path(tmp) / "distribution.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        for path in Path(tmp).iterdir():
            path.replace(output / path.name)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=BASE / "balanced")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--per-domain", type=int, default=6000)
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir, args.seed, args.per_domain, args.download), indent=2))
