"""Strict answer protocol. Unparseable responses are never model failures."""

import re
from fractions import Fraction
from string import ascii_uppercase
from scripts.p1.taxonomy import TASKS
from scripts.check_balance import source_from_id

REGISTRY = {
    **TASKS,
    **dict.fromkeys(
        ("osr_physics", "osr_biology", "osr_chemistry", "medqa", "medmcqa", "sciq"),
        "choice",
    ),
}
VERSION = "rc1"
ERRORS = {
    "timeout",
    "api_error",
    "truncated",
    "invalid_response",
    "invalid_gold",
    "unsupported",
    "evaluator_error",
}


def render(question: str, choices: list | None, kind: str) -> str:
    """Explicit input allowlist, never interpolate the full row."""
    if not question.strip():
        raise ValueError("empty")
    if kind == "choice":
        if not choices or not 3 <= len(choices) <= 10:
            raise ValueError("choice count")
        body = "\n".join(f"{ascii_uppercase[i]}. {v}" for i, v in enumerate(choices))
        return question + "\n" + body + "\nReturn only the letter of your final choice."
    if choices:
        raise ValueError("unexpected choices")
    instruction = {
        "label": "Return only yes, no or maybe.",
        "number": "Return only the final number in the requested units, without the unit label.",
        "boxed_math": "Return only the final answer as an integer, decimal or fraction.",
    }
    return question + "\n" + instruction[kind]


def extract(text: str) -> str:
    if not isinstance(text, str) or not text.strip() or len(text) > 32000:
        raise ValueError("invalid response")
    text = text.strip()
    matches = list(
        re.finditer(
            r"(?im)^\s*(?:final answer|answer|the answer is)\b[ \t]*:?[ \t]*(.+)$", text
        )
    )
    if matches:
        if len(matches) != 1 or matches[0].end() != len(text):
            raise ValueError("ambiguous")
        text = matches[0][1].strip()
    if text.startswith(r"\boxed{") and text.endswith("}"):
        text = text[7:-1]
    return text.strip()


def number(text: str, unit: str | None = None) -> Fraction:
    """Exact rational grammar, no evaluation of expressions or implicit units."""
    t = text.strip()
    if unit and t.endswith(" " + unit):
        t = t[: -len(unit)].strip()
    if len(t) > 120:
        raise ValueError("long")
    t = t.replace("−", "-")
    match = re.fullmatch(r"([+-]?)\\(?:d|t)?frac\{([+-]?\d+)\}\{(\d+)\}", t)
    if match:
        return (-1 if match[1] == "-" else 1) * Fraction(int(match[2]), int(match[3]))
    if re.fullmatch(r"[+-]?\d+\s*/\s*\d+", t):
        return Fraction(t.replace(" ", ""))
    if not re.fullmatch(r"[+-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)", t):
        raise ValueError("not a scalar")
    return Fraction(t.replace(",", ""))


def choice(text, opts, mode="letter"):
    if mode in ("zero", "one"):
        if not re.fullmatch(r"\d{1,2}", text):
            raise ValueError()
        i = int(text) - (mode == "one")
        if not 0 <= i < len(opts):
            raise ValueError()
        return i
    if mode == "text":
        return opts.index(text)
    m = re.fullmatch(r"\(?([A-Ja-j])\)?(?:[.):](?:\s+(.+))?)?", text)
    if m:
        if text.startswith("(") and not text.startswith("(" + m[1] + ")"):
            raise ValueError()
        i = ord(m[1].upper()) - 65
        if i >= len(opts) or (m[2] and m[2] != opts[i]):
            raise ValueError()
        return i
    if text in opts:
        return opts.index(text)
    raise ValueError("unresolved")


def reference(row: dict, kind: str):
    gold = row["answer_text"]
    if not isinstance(gold, str) or not gold.strip():
        raise ValueError()
    if kind == "choice":
        idx = row["answer_index"]
        opts = row["choices"]
        if (
            not opts
            or not 3 <= len(opts) <= 10
            or len(set(opts)) != len(opts)
            or type(idx) != int
            or not 0 <= idx < len(opts)
            or opts[idx] != gold
        ):
            raise ValueError()
        return idx
    if kind == "label":
        if gold.lower() not in {"yes", "no", "maybe"} or not all(
            x.strip() for x in row["prompt"].partition("Question:")
        ):
            raise ValueError()
        return gold.lower()
    if kind == "boxed_math":
        if gold.count(r"\boxed{") != 1 or re.search(
            r"(?i)\b(prove|show that|justify)\b", row["prompt"]
        ):
            raise NotImplementedError
        m = re.search(r"\\boxed\{((?:[^{}]|\{[^{}]*\})*)\}\s*\$?[. !]*$", gold)
        if not m:
            raise NotImplementedError
        try:
            return number(m[1])
        except (ValueError, ZeroDivisionError):
            raise NotImplementedError
    if kind == "number":
        return number(gold)
    raise NotImplementedError


def grade(
    row: dict,
    response: str,
    status="ok",
    *,
    mode="letter",
    unit=None,
    tolerance=Fraction(0),
) -> dict:
    def result(state, passed=None):
        return dict(
            status=state, passed=passed, score=None if passed is None else int(passed)
        )

    if status != "ok":
        if status not in ERRORS:
            raise ValueError(status)
        return result(status)
    kind = REGISTRY.get(source_from_id(row["id"]))
    try:
        gold = reference(row, kind)
    except NotImplementedError:
        return result("unsupported")
    except (ValueError, TypeError, KeyError, ZeroDivisionError):
        return result("invalid_gold")
    try:
        text = extract(response)
        if kind == "choice":
            ok = choice(text, row["choices"], mode) == gold
        elif kind == "label":
            if text.lower() not in ("yes", "no", "maybe"):
                raise ValueError()
            ok = text.lower() == gold
        else:
            if tolerance < 0:
                raise ValueError()
            ok = abs(number(text, unit) - gold) <= tolerance
        return result("ok", ok)
    except (ValueError, ZeroDivisionError):
        return result("invalid_response")
    except (TypeError, IndexError):
        return result("evaluator_error")
