"""R3. Overlay, never change source text."""

from pathlib import Path
import re, json
from collections import Counter
from scripts.p1.leakage import originals, export, write, BASE
from scripts.check_balance import source_from_id
from scripts.domain_registry import DATASET_BY_KEY
from scripts.screen_training import rows

TASKS = {
    "svamp": "number",
    "gsm8k": "number",
    "pubmedqa": "label",
    "hendrycks_math": "boxed_math",
    "ncert": "worked",
    "medquad": "open",
}
TYPES = {
    "choice": "choice_text",
    "number": "scalar",
    "label": "yes_no_maybe",
    "boxed_math": "expression",
    "worked": "solution",
    "open": "narrative",
}
MEDIA = r"(?i)\b(?:see|using|following|shown in|refer to|given in|in) (?:the )?(?:diagram|graph|image|table|fig(?:ure)?\.?)(?:\s|$)|\b(?:figure|diagram|table|graph|image) (?:above|below|shows|given)|<image>|\[asy\]|includegraphics"
LEAK = r"(?im)^\s*(?:(?:correct |final )?answer|solution|answer key)\s*[:=]|####\s*\d"


def flag(r: dict) -> list[str]:
    prompt = r["prompt"]
    choices = r["choices"] or []
    content = "\n".join([prompt, *choices])
    reasons = []
    if re.search(MEDIA, content):
        reasons.append("media_or_table")
    if re.search(LEAK, content):
        reasons.append("possible_solution")
    if any(
        content.count(a) != content.count(b)
        for a, b in [("{", "}"), (r"\(", r"\)"), (r"\[", r"\]")]
    ):
        reasons.append("math_delimiters")
    if len(set(o.strip().lower() for o in choices)) != len(choices):
        reasons.append("case_sensitive_options")
    if r["id"].startswith("pubmedqa:") and not all(
        x.strip() for x in prompt.partition("Question:")
    ):
        reasons.append("context")
    return reasons


def classify(r: dict, rev: dict, groups: dict, pending: set) -> dict:
    uid = r["id"]
    src = source_from_id(uid)
    domain = r["domain"]
    task = "choice" if r["choices"] else TASKS[src]
    tags = flag(r)
    if uid in pending:
        tags.append("pair_review")
    source = rev.get(src)
    spec = DATASET_BY_KEY.get(src)
    sub = uid.split(":")[1] if src == "hendrycks_math" else None
    return dict(
        query_id=uid,
        original_domain=domain,
        normalized_domain="science_mixed" if src == "sciq" else domain,
        subdomain=sub,
        dataset_source=src,
        source_revision=source[1] if source else None,
        source_repo=source[0] if source else spec.repo_id,
        source_split=r["source_split"],
        split=r["split"],
        canonical_group_id=groups.get(uid, uid),
        task_type=task,
        answer_type=TYPES[task],
        question_format="multiple_choice" if r["choices"] else "constructed_response",
        number_of_choices=len(r["choices"] or []),
        language=None,
        difficulty=None,
        difficulty_source=None,
        capability=None,
        evaluator_id=None,
        validation_status="REVIEW" if tags else "SCREENED",
        flags=tags,
    )


def run(out: Path, small=False):
    raw = originals()
    pending = set(json.loads((out / "pending.json").read_text()))
    groups = json.loads((out / "groups.json").read_text())
    rev = {}
    for name, item in json.loads((BASE / "distribution.json").read_text())[
        "sources"
    ].items():
        repo, tail = item["url"].split("/datasets/")[1].split("/resolve/")
        key = Path(name).stem
        rev[{"medquad": "medquad", "ncert0": "ncert"}.get(key, "osr_" + key)] = (
            repo,
            tail.split("/")[0],
        )
    meta = [classify(r, rev, groups, pending) for r in (raw[:300] if small else raw)]
    export(out / "metadata.jsonl", meta)
    write(
        out / "R3.json",
        dict(
            n=len(meta),
            flags=Counter(t for m in meta for t in m["flags"]),
            review=sum(bool(m["flags"]) for m in meta),
            domain=Counter(m["normalized_domain"] for m in meta),
            tasks=Counter(m["task_type"] for m in meta),
            unknown_revision=sum(not m["source_revision"] for m in meta),
        ),
    )
    export(
        out / "expert.jsonl",
        (m for m in meta if m["flags"] or m["dataset_source"] == "sciq"),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]), "--small" in sys.argv)
