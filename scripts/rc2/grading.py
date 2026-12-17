"""Conservative exact grammar. A mismatch of free text is not proof of error."""

import re
from fractions import Fraction as F
from scripts.p1.evaluation import number, extract
from scripts.p1.polynomial import coefficients
from scripts.rc2.source import Path, lines, read_json, RC, Counter
from scripts.p1.leakage import originals, write, export

UNITS = {
    "m": ("length", 1),
    "cm": ("length", F(1, 100)),
    "km": ("length", 1000),
    "mm": ("length", F(1, 1000)),
    "s": ("time", 1),
    "ms": ("time", F(1, 1000)),
    "min": ("time", 60),
    "h": ("time", 3600),
    "kg": ("mass", 1),
    "g": ("mass", F(1, 1000)),
    "mg": ("mass", F(1, 1000000)),
    "m/s": ("speed", 1),
    "km/h": ("speed", F(5, 18)),
    "L": ("volume", 1),
    "mL": ("volume", F(1, 1000)),
    **{
        k: (k, 1)
        for k in (
            "K",
            "J",
            "W",
            "N",
            "A",
            "V",
            "Hz",
            "Pa",
            "mol",
            "mol/L",
            "M",
            "C",
            "Ω",
            "T",
            "%",
            "eV",
            "m/s²",
            "dB",
            "bar",
        )
    },
}


def clean(t: str):
    t = " ".join(t.split()).removesuffix(".").strip().replace("−", "-")
    if re.fullmatch(r"\*\*[^*]+\*\*", t):
        t = t[2:-2].strip().removesuffix(".")
    return t


def scalar(s):
    m = re.fullmatch(r"([+-]?(?:\d+\.?\d*|\.\d+))(?:[eE]|\s*×\s*10\^)([+-]?\d{1,2})", s)
    if m:
        return F(m[1]) * F(10) ** int(m[2])
    return number(s)


def parse(t: str):
    if not isinstance(t, str) or not t.strip() or len(t) > 120:
        raise ValueError()
    t = clean(t)
    if not t or "**" in t:
        raise ValueError()
    if t.startswith(r"\(") and t.endswith(r"\)"):
        t = t[2:-2].strip()
    if t.startswith(r"\{") and t.endswith(r"\}"):
        return ("set", frozenset(number(x.strip()) for x in t[2:-2].split(",")))
    m = re.fullmatch(r"([+-]?(?:\d+(?:/\d+)?)?)\s*\\sqrt\{(\d{1,7})\}", t)
    if m:
        c = F(m[1] + "1" if m[1] in ("", "-", "+") else m[1])
        v = int(m[2]) * c * abs(c)
        return "real", v
    if " " in t:
        part, unit = t.rsplit(" ", 1)
        if unit in UNITS:
            name, factor = UNITS[unit]
            return "unit:" + name, scalar(part) * factor
    v = scalar(t)
    return "real", v * abs(v)


def math_gold(r):
    s = r["answer_text"]
    if s.count(r"\boxed{") != 1 or re.search(
        r"(?i)\b(prove|justify|show that|explain)\b", r["prompt"]
    ):
        raise ValueError()
    m = re.search(r"\\boxed\{((?:[^{}]|\{[^{}]*\})*)\}([\s.$!]|\\\]|\\\))*\Z", s)
    if not m:
        raise ValueError()
    g = m[1].strip()
    if re.fullmatch(r"[\d,+-]+", g) and "," in g:
        raise ValueError()
    if parse(g)[0] not in ("real", "set"):
        raise ValueError()
    return g


def kind_of(r):
    g = clean(r["gold"])
    if re.search(
        r"(?i)\b(approximately|approximate|about|roughly|estimate|estimation|round to|significant figures|nearest|order of magnitude)\b|[≈~]",
        r["prompt"] + " " + g,
    ):
        return "rubric"
    try:
        k = parse(g)[0]
        return "quantity" if k.startswith("unit:") else k
    except (ValueError, ZeroDivisionError):
        if (
            1 < len(g) <= 42
            and re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*(?: [A-Za-z0-9-]+){0,3}", g)
            and not re.search(
                r"(?i)\b(yes|no|none|either|or|not|and|nothing|both|than|because|it|depends|unknown|true|false)\b",
                g,
            )
        ):
            return "term"
        return "rubric"


def evaluate(gold, response, kind, aliases=()):
    """Strict mode: only approved aliases are accepted; unknown text abstains."""
    if kind not in ("quantity", "term", "real", "set", "polynomial"):
        return "unsupported", None

    def decode(s):
        if kind == "polynomial":
            return coefficients(s)
        if kind == "term":
            if not isinstance(s, str) or not clean(s):
                raise ValueError()
            return clean(s)
        k, v = parse(s)
        if ("quantity" if k.startswith("unit:") else k) != kind:
            raise ValueError()
        return k, v

    try:
        ref = decode(gold)
    except (ValueError, TypeError, ZeroDivisionError):
        return "invalid_gold", None
    try:
        pred = decode(extract(response))
    except (ValueError, TypeError, ZeroDivisionError):
        return "invalid_response", None
    if kind == "term" and pred != ref and pred not in aliases:
        return "review", None
    return "ok", True if kind == "term" else pred == ref


def run(out: Path):
    prior = {r["uid"]: r for r in lines(out / "prior_review.jsonl")}
    sample = set(read_json(out / "math_development.json"))
    restored = []
    recovered = Counter()
    for r in originals():
        uid = r["id"]
        route = prior.get(uid, {}).get("route")
        if route == "CASE_DISTINCT":
            gold = r["answer_text"]
            kind = "choice"
        elif route == "CHECK_MATH":
            try:
                gold = math_gold(r)
            except (ValueError, ZeroDivisionError):
                continue
            kind = parse(gold)[0]
            if evaluate(gold, gold, kind) != ("ok", True):
                raise ValueError(uid)
        else:
            continue
        restored.append(
            dict(
                uid=uid,
                reference=gold,
                method=kind,
                domain=r["domain"],
                split=r["split"],
                route=route,
                development=uid in sample,
            )
        )
        recovered[kind] += 1
    new = []
    for r in lines(out / "screened.jsonl"):
        k = kind_of(r)
        if k != "rubric" and evaluate(r["gold"], r["gold"], k) != ("ok", True):
            k = "rubric"
        new.append(dict(r, method=k))
    export(out / "restored.jsonl", restored)
    export(out / "typed.jsonl", new)
    write(
        out / "R12.json",
        dict(
            recovered=recovered,
            math_sample_parsed=sum(r["development"] for r in restored),
            new_methods=Counter(r["topic"] + "/" + r["method"] for r in new),
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
