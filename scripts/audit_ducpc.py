"""R0/R1. Run from repository root with Python 3.10+ and LF line endings."""
import argparse
import hashlib
import json
import platform
import re
from collections import Counter, defaultdict
from pathlib import Path

BASE = "f495efa985dc994737126de2b05a468d3592c092"
BLOBS = {"train.jsonl": "118f63c0fb9bb6462a2736a123f822e61cd640f8",
         "validation.jsonl": "d8535e76ebba8f4f30e51f9b14d145c041cfc967",
         "test.jsonl": "526ca964f7021da7ede435faf90dff800042fbf0",
         "distribution.json": "c100003b19dee8e2df92cb2832e4c143426589aa"}


def verify(path, expected):
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    if blob != expected:
        raise ValueError(f"Unexpected input {path}: {blob}. Check version and line endings.")
    return dict(git_blob=blob, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))


def quantiles(values):
    from math import ceil
    a = sorted(values)
    return {f"p{q}": a[ceil(q * len(a) / 100) - 1] for q in (50, 90, 95, 99, 100)}


def audit(folder):
    files = {f: verify(folder / f, sha) for f, sha in BLOBS.items()}
    report = json.loads((folder / "distribution.json").read_text(encoding="utf-8"))
    counts, sources, sizes, answers = Counter(), Counter(), Counter(), Counter()
    positions, lens = defaultdict(Counter), defaultdict(list)
    ids, prompts, flags, errors = set(), set(), [], Counter()
    for split, expected in report["splits"].items():
        domains = Counter()
        with (folder / (split + ".jsonl")).open(encoding="utf-8") as stream:
            for line, raw in enumerate(stream, 1):
                row = json.loads(raw)
                uid, domain, prompt = row["id"], row["domain"], row["prompt"]
                opts, idx, gold = row["choices"], row["answer_index"], row["answer_text"]
                src = uid.split(":")[0]
                if src == "osr":
                    src += "_" + uid.split(":")[1]
                kind = "mcq" if opts else "no_choices"
                norm = " ".join(prompt.lower().split())
                checks = {"empty": not norm or not gold.strip(), "duplicate_id": uid in ids,
                          "duplicate_prompt": norm in prompts, "split": row["split"] != split or row["source_split"] != "train",
                          "control_character": bool(re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", prompt + gold))}
                if opts:
                    n = len(opts)
                    sizes[n] += 1
                    checks["options"] = not 3 <= n <= 10 or not all(o.strip() for o in opts) or len(set(opts)) != n
                    if type(idx) is not int or not 0 <= idx < n or opts[idx] != gold:
                        checks["answer_index"] = True
                    else:
                        positions[f"{domain}/{n}"][chr(65 + idx)] += 1
                        answers["after_D" if idx > 3 else "A_to_D"] += 1
                    if len({o.strip().lower() for o in opts}) < n:
                        flags.append(dict(id=uid, split=split, line=line, reason="options_lower_strip"))
                else:
                    checks["unexpected_index"] = idx is not None
                errors.update(k for k, fail in checks.items() if fail)
                ids.add(uid)
                prompts.add(norm)
                domains[domain] += 1
                counts[f"{split}/{domain}/{src}/{kind}"] += 1
                sources[src] += 1
                lens[src + "/prompt"].append(len(prompt))
                lens[src + "/answer"].append(len(gold))
        if domains != expected["by_domain"] or sum(domains.values()) != expected["total"]:
            raise ValueError(f"Split mismatch: {split}")
    if sources != report["by_dataset"] or sum(counts.values()) != 30000:
        raise ValueError("Dataset counts mismatch")
    manifest = dict(base_commit=BASE, python=platform.python_version(), dependencies="stdlib",
                    seed_reported=report["seed"], files=files)
    result = dict(rows=sum(counts.values()), unique_ids=len(ids), unique_prompts=len(prompts),
                  errors=errors, review=flags, by_split_domain_source_format=counts,
                  options=sizes, answer_range=answers, by_domain_option_count_position=positions,
                  chars={k: quantiles(v) for k, v in lens.items()}, difficulty=None)
    return manifest, result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    manifest, result = audit(Path("data/balanced"))
    out.mkdir(parents=True, exist_ok=True)
    for name, obj in [("manifest", manifest), ("audit_before", result)]:
        (out / (name + ".json")).write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(result["rows"], result["errors"], len(result["review"]))
    if result["errors"]:
        raise SystemExit(1)
