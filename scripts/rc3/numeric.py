"""R16. Numeric policies in canonical units. No implicit precision."""

from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
from scripts.rc2.source import (
    lines,
    read_json,
    require,
    sha,
    baseline,
    REP,
    write,
    export,
)
from scripts.rc2.grading import clean, scalar, UNITS, extract, evaluate

BASE = Path("data/final1")


def verify_inputs():
    baseline()
    require(sha(BASE / "R15.json") == sha(REP / "R15.json"), "R15")
    for p, h in read_json(REP / "R15.json")["sha256"].items():
        require(sha(BASE / p) == h, p)


@dataclass(frozen=True)
class Policy:
    mode: str = "unspecified"
    value: F = F(0)
    evidence: str = ""

    def __post_init__(self):
        if self.mode not in {
            "unspecified",
            "exact",
            "absolute",
            "relative",
            "step",
        } or (self.mode != "unspecified" and not self.evidence.strip()):
            raise ValueError("unsupported or undocumented policy")
        if (
            not isinstance(self.value, (F, int))
            or self.value < 0
            or (self.mode in {"absolute", "relative", "step"}) != (self.value > 0)
        ):
            raise ValueError("invalid precision")


def decode(text: str, kind: str):
    t = clean(text)
    if not t or len(t) > 120:
        raise ValueError()
    if t.startswith(r"\(") and t.endswith(r"\)"):
        t = t[2:-2].strip()
    if kind == "real":
        return "scalar", scalar(t)
    if kind != "quantity":
        raise ValueError()
    part, unit = t.rsplit(" ", 1)
    dim, factor = UNITS[unit]
    return dim, scalar(part) * factor


def compare(gold, response, kind, policy=Policy()):
    """Non-exact predictions without evidence abstain. Step uses half away from zero."""
    try:
        d, g = decode(gold, kind)
    except (ValueError, KeyError, AttributeError, ZeroDivisionError):
        return "invalid_gold", None
    try:
        e, x = decode(extract(response), kind)
    except (ValueError, KeyError, AttributeError, ZeroDivisionError):
        return "invalid_response", None
    if e != d:
        return "dimension_mismatch", False
    if x == g:
        return "equal", True
    if policy.mode == "unspecified":
        return "precision_review", None
    if policy.mode == "exact":
        return "different", False
    if policy.mode == "relative" and not g:
        return "zero_reference_review", None
    if policy.mode == "step":

        def rounded(n):
            return (-1 if n < 0 else 1) * int(abs(n) / policy.value + F(1, 2))

        return "step", rounded(x) == rounded(g)
    limit = policy.value * (abs(g) if policy.mode == "relative" else 1)
    return policy.mode, abs(x - g) <= limit


def run(out: Path):
    verify_inputs()
    rows = []
    for q in lines(BASE / "supplement.jsonl"):
        k = q["method"]
        if k == "term":
            continue
        reason, ok = compare(q["gold"], q["gold"], k)
        rows.append(
            dict(
                uid=q["uid"],
                kind=k,
                precision="unspecified",
                dimension=decode(q["gold"], k)[0] if ok else None,
                reason=reason,
            )
        )
    export(out / "numeric_rules.jsonl", rows)
    write(
        out / "R16.json",
        dict(
            checks=Counter(r["reason"] for r in rows),
            methods=Counter(r["kind"] for r in rows),
            before=evaluate("2.1 kg", "2.09 kg", "quantity"),
            after=compare("2.1 kg", "2.09 kg", "quantity"),
            approved_tolerances=0,
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
