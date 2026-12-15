"""Unified schema normalizer for heterogeneous Hugging Face domain datasets.

Every record is normalized into a consistent JSONL schema suitable for:
  - Fine-tuning a lightweight complexity-aware LLM router
  - Running quality & quantization-degradation evaluations across difficulty tiers
"""

from __future__ import annotations

import datetime
import json
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .domain_registry import DatasetSpec


def to_jsonable(value: Any) -> Any:
    """Recursively convert arbitrary HF/Arrow/PIL objects into JSON-serializable data."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, bytes):
        return {"_type": "bytes", "length": len(value)}
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_jsonable(v) for v in value]
    # Handle numpy scalars / arrays without requiring numpy import
    item_fn = getattr(value, "item", None)
    if callable(item_fn):
        try:
            return to_jsonable(item_fn())
        except Exception:
            pass
    tolist_fn = getattr(value, "tolist", None)
    if callable(tolist_fn):
        try:
            return to_jsonable(tolist_fn())
        except Exception:
            pass
    # Handle PIL Images or HF Image objects gracefully
    cls_name = type(value).__name__
    if "Image" in cls_name and hasattr(value, "size"):
        return {
            "_type": "image",
            "mode": getattr(value, "mode", None),
            "size": list(value.size) if isinstance(getattr(value, "size", None), (list, tuple)) else None,
        }
    return str(value)


def matches_row_filter(row: Dict[str, Any], row_filter: Optional[Dict[str, List[str]]]) -> bool:
    """Return True if a row passes all case-insensitive field inclusion filters."""
    if not row_filter:
        return True
    for field_name, allowed_values in row_filter.items():
        allowed_lower = {v.strip().lower() for v in allowed_values}
        raw_val = row.get(field_name)
        if raw_val is None:
            # Try case-insensitive key lookup if exact key wasn't found
            for k, v in row.items():
                if k.lower() == field_name.lower():
                    raw_val = v
                    break
        if raw_val is None:
            return False
        if str(raw_val).strip().lower() not in allowed_lower:
            return False
    return True


def _map_level_string(level_val: Any) -> Optional[Tuple[str, str]]:
    """Map MATH-style 'Level 1'..'Level 5' or numeric 1..5 to canonical difficulty."""
    if level_val is None:
        return None
    text = str(level_val).strip()
    m = re.search(r"(\d+)", text)
    if not m:
        return None
    lvl = int(m.group(1))
    if lvl <= 2:
        return ("easy", f"level_{lvl}")
    if lvl == 3:
        return ("medium", f"level_{lvl}")
    return ("hard", f"level_{lvl}")


def _map_difficulty_word(val: Any) -> Optional[Tuple[str, str]]:
    """Map common difficulty strings (easy/middle/medium/hard/expert) to canonical tier."""
    if val is None:
        return None
    low = str(val).strip().lower()
    if not low:
        return None
    if low in {"easy", "simple", "basic", "low", "elementary"}:
        return ("easy", low)
    if low in {"medium", "middle", "moderate", "intermediate"}:
        return ("medium", low)
    if low in {"hard", "difficult", "high", "expert", "challenging", "competition", "olympiad"}:
        return ("hard", low)
    return None


def resolve_difficulty(
    spec: DatasetSpec,
    row: Dict[str, Any],
    config_name: Optional[str] = None,
    source_file: Optional[str] = None,
) -> Tuple[str, str]:
    """Determine (canonical_difficulty, fine_difficulty_label) for a single record.

    Priority:
      1. Explicit per-row level/difficulty metadata (MATH, SuperGPQA, LiveCodeBench, LongBench-v2)
      2. Explicit per-config mapping (ARC-Easy vs ARC-Challenge, MMLU sub-levels)
      3. Filename hints for raw snapshot datasets (e.g. BFCL simple vs multi_turn)
      4. DatasetSpec default difficulty
    """
    # 1. Per-row `level` (e.g. Hendrycks MATH / MATH-500)
    if "level" in row and row["level"] is not None:
        mapped = _map_level_string(row["level"])
        if mapped:
            return mapped

    # 2. Per-row `difficulty` (e.g. SuperGPQA, LiveCodeBench, LongBench-v2)
    for key in ("difficulty", "Difficulty", "question_difficulty"):
        if key in row and row[key] is not None:
            mapped = _map_difficulty_word(row[key])
            if mapped:
                return mapped

    # 3. Per-config difficulty map
    if config_name and config_name in spec.config_difficulty_map:
        tier = spec.config_difficulty_map[config_name]
        return (tier, f"{tier}:{config_name}")

    # 4. Snapshot filename hints (useful for BFCL jsonl categories)
    if source_file:
        fname = source_file.lower()
        if any(tok in fname for tok in ("multi_turn", "irrelevance", "live_multiple", "live_parallel", "memory")):
            return ("hard", f"hard:{source_file}")
        if any(tok in fname for tok in ("multiple", "parallel", "java", "javascript", "rest")):
            return ("medium", f"medium:{source_file}")
        if "simple" in fname:
            return ("easy", f"easy:{source_file}")

    return (spec.difficulty, spec.difficulty_label)


def _format_messages(messages: Any) -> str:
    """Flatten chat message lists (e.g., HealthBench, WildBench, Arena-Hard, BFCL) into text."""
    if isinstance(messages, str):
        return messages.strip()
    if isinstance(messages, list):
        parts: List[str] = []
        for item in messages:
            if isinstance(item, str):
                parts.append(item.strip())
            elif isinstance(item, dict):
                role = item.get("role") or item.get("from") or ""
                content = item.get("content") or item.get("value") or item.get("text") or ""
                if isinstance(content, list):
                    content = "\n".join(str(c) for c in content)
                prefix = f"[{role}] " if role else ""
                parts.append(f"{prefix}{str(content).strip()}")
            elif isinstance(item, list):
                parts.append(_format_messages(item))
        return "\n\n".join(p for p in parts if p)
    return str(messages).strip()


def _join_non_empty(parts: Iterable[Optional[str]], sep: str = "\n\n") -> str:
    cleaned = [str(p).strip() for p in parts if p is not None and str(p).strip()]
    return sep.join(cleaned)


def _extract_choices(row: Dict[str, Any]) -> Optional[List[str]]:
    """Extract multiple-choice options from common Hugging Face benchmark formats."""
    # Standard list fields: `choices`, `options`, `endings`
    for field_name in ("choices", "options", "endings"):
        val = row.get(field_name)
        if val is None:
            continue
        if isinstance(val, list) and val:
            return [str(x) for x in val]
        if isinstance(val, dict):
            # AI2-ARC format: {"label": ["A", ...], "text": ["...", ...]}
            if "text" in val and isinstance(val["text"], list):
                return [str(x) for x in val["text"]]
            # MedQA dict format: {"A": "...", "B": "..."}
            if all(isinstance(k, str) for k in val.keys()):
                return [f"{k}: {v}" for k, v in sorted(val.items())]

    # MedMCQA format: opa, opb, opc, opd
    if all(k in row for k in ("opa", "opb", "opc", "opd")):
        return [str(row[k]) for k in ("opa", "opb", "opc", "opd") if row[k] is not None]

    # LongBench-v2 format: choice_A .. choice_D
    if any(k in row for k in ("choice_A", "choice_B")):
        return [str(row[k]) for k in ("choice_A", "choice_B", "choice_C", "choice_D") if row.get(k) is not None]

    # WinoGrande format: option1, option2
    if "option1" in row and "option2" in row:
        return [str(row["option1"]), str(row["option2"])]

    # GPQA format: Correct Answer + Incorrect Answer 1..3
    if "Correct Answer" in row and "Incorrect Answer 1" in row:
        opts = [
            row.get("Correct Answer"),
            row.get("Incorrect Answer 1"),
            row.get("Incorrect Answer 2"),
            row.get("Incorrect Answer 3"),
        ]
        return [str(x) for x in opts if x is not None]

    # SciQ format: correct_answer + distractor1..3
    if "correct_answer" in row and "distractor1" in row:
        opts = [
            row.get("correct_answer"),
            row.get("distractor1"),
            row.get("distractor2"),
            row.get("distractor3"),
        ]
        return [str(x) for x in opts if x is not None]

    # LAB-Bench format: ideal + distractors
    if "ideal" in row and isinstance(row.get("distractors"), list):
        return [str(row["ideal"])] + [str(d) for d in row["distractors"]]

    # TruthfulQA multiple_choice format
    if isinstance(row.get("mc1_targets"), dict) and isinstance(row["mc1_targets"].get("choices"), list):
        return [str(x) for x in row["mc1_targets"]["choices"]]

    return None


def _extract_prompt(spec: DatasetSpec, row: Dict[str, Any]) -> str:
    """Extract the user-facing prompt string across all Group 1 dataset formats."""
    # SVAMP: Body + Question
    if "Body" in row and "Question" in row:
        return _join_non_empty([row.get("Body"), row.get("Question")])

    # MuSR: narrative + question
    if "narrative" in row and "question" in row:
        return _join_non_empty([row.get("narrative"), row.get("question")])

    # PubMedQA: context (dict with contexts list) + question
    if "context" in row and "question" in row:
        ctx = row["context"]
        if isinstance(ctx, dict) and isinstance(ctx.get("contexts"), list):
            ctx_text = "\n".join(str(c) for c in ctx["contexts"])
        elif isinstance(ctx, dict) and isinstance(ctx.get("sentences"), list):
            # HotpotQA distractor context
            titles = ctx.get("title") or []
            sents = ctx.get("sentences") or []
            blocks = []
            for idx, sent_list in enumerate(sents):
                title = titles[idx] if idx < len(titles) else f"Doc {idx + 1}"
                body = " ".join(str(s) for s in sent_list) if isinstance(sent_list, list) else str(sent_list)
                blocks.append(f"### {title}\n{body}")
            ctx_text = "\n\n".join(blocks)
        else:
            ctx_text = str(ctx)
        return _join_non_empty([ctx_text, f"Question: {row['question']}"])

    # LongBench / FinQA / SciQ / HaluEval with context/support/knowledge + input/question
    if "context" in row and "input" in row:
        return _join_non_empty([str(row["context"]), str(row["input"])])
    if "knowledge" in row and "question" in row:
        return _join_non_empty([f"Knowledge: {row['knowledge']}", f"Question: {row['question']}"])
    if "document" in row and "summary" in row:
        return _join_non_empty([f"Document: {row['document']}", f"Summary: {row['summary']}"])
    if "dialogue_history" in row and "response" in row:
        return _join_non_empty([f"Dialogue: {row['dialogue_history']}", f"Response: {row['response']}"])
    if "support" in row and "question" in row:
        return _join_non_empty([row.get("support"), row.get("question")])

    # Arena-Hard / WildBench / HealthBench / BFCL multi-turn
    for conv_key in ("conversation_input", "turns"):
        if conv_key in row and row[conv_key]:
            return _format_messages(row[conv_key])

    # General single-field priority list covering Math, Physics, Coding, SWE, Legal, QA, Safety
    for field_name in (
        "problem_statement",  # SWE-bench
        "instruct_prompt",  # BigCodeBench
        "complete_prompt",  # BigCodeBench fallback
        "question_content",  # LiveCodeBench
        "problem",  # MATH, AIME, OlympiadBench, UGPhysics, PHYSICS
        "question",  # GSM8K, MMLU, MMLU-Pro, MedQA, MedMCQA, SuperGPQA, HLE, LAB-Bench, BFCL
        "Question",  # GPQA
        "prompt",  # IFEval, HumanEval, HealthBench, WildGuardMix
        "input",  # BBH, GSM-HARD, RULER
        "ctx",  # HellaSwag
        "sentence",  # WinoGrande
        "text",  # MBPP, LegalBench
        "query",  # Generic QA
        "user_query",  # HaluEval general
    ):
        val = row.get(field_name)
        if val is not None:
            formatted = _format_messages(val) if isinstance(val, (list, dict)) else str(val).strip()
            if formatted:
                return formatted

    # Last-resort fallback: serialize compact JSON of the row (excluding huge binary/image data)
    return json.dumps(to_jsonable(row), ensure_ascii=False)[:4000]


def _extract_answer(row: Dict[str, Any], choices: Optional[List[str]]) -> Optional[str]:
    """Extract reference answer or target label as a string when available."""
    for field_name in (
        "final_answer",
        "answer",
        "Answer",
        "Correct Answer",
        "correct_answer",
        "answer_choice",
        "ideal",
        "final_decision",
        "target",
        "solution",
        "canonical_solution",
        "code",
        "patch",
        "best_answer",
        "right_answer",
        "answerKey",
        "answer_index",
        "answer_idx",
        "cop",
        "label",
        "hallucination",
        "prompt_harm_label",
        "ground_truth",
    ):
        val = row.get(field_name)
        if val is None:
            continue
        if isinstance(val, dict):
            # TriviaQA answer dict: {"value": "...", "aliases": [...]}
            if "value" in val:
                return str(val["value"])
            return json.dumps(to_jsonable(val), ensure_ascii=False)
        if isinstance(val, list):
            if not val:
                continue
            return json.dumps(to_jsonable(val), ensure_ascii=False)
        # Resolve numeric choice index to readable text when helpful while keeping index
        if field_name in {"cop", "label", "answer_index"} and isinstance(val, int) and choices:
            if 0 <= val < len(choices):
                return f"{val} ({choices[val]})"
        text = str(val).strip()
        if text:
            return text
    return None


def normalize_record(
    spec: DatasetSpec,
    row: Dict[str, Any],
    repo_id: str,
    config_name: Optional[str],
    split_name: str,
    index: int,
    source_file: Optional[str] = None,
) -> Dict[str, Any]:
    """Convert a raw dataset row into the canonical normalized dictionary."""
    choices = _extract_choices(row)
    prompt = _extract_prompt(spec, row)
    answer = _extract_answer(row, choices)
    difficulty, difficulty_label = resolve_difficulty(
        spec=spec,
        row=row,
        config_name=config_name,
        source_file=source_file,
    )

    cfg_tag = config_name or "default"
    record_id = f"{spec.key}:{cfg_tag}:{split_name}:{index}"

    # Keep raw fields in metadata (sanitized so images/bytes never break JSONL serialization)
    sanitized_meta = to_jsonable(row)
    if source_file:
        sanitized_meta["_source_file"] = source_file

    return {
        "id": record_id,
        "dataset": spec.key,
        "dataset_name": spec.name,
        "domain": spec.domain,
        "subdomain": spec.subdomain,
        "difficulty": difficulty,
        "difficulty_label": difficulty_label,
        "task_type": spec.task_type,
        "repo_id": repo_id,
        "config": config_name,
        "split": split_name,
        "prompt": prompt,
        "choices": choices,
        "answer": answer,
        "metadata": sanitized_meta,
    }
