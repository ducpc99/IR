"""R23. Rebuild RC3 from immutable RC1/RC2 inputs. No network or inference."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys, unicodedata, csv
from collections import Counter
from scripts.rc3 import (
    numeric,
    leakage,
    registry,
    controls,
    review,
    distribution,
    recovery,
)
from scripts.rc2.source import RC, lines, read_json, write, require, sha
from scripts.p1.leakage import originals


def key(t):
    return " ".join(unicodedata.normalize("NFC", t).split())


def check(out: Path):
    numeric.verify_inputs()
    ids = read_json(out / "technical_ids.json")
    active = set(ids)
    require(len(ids) == len(active), "duplicate IDs")
    routes = {r["uid"] for r in lines(out / "routes.jsonl") if r["self_check"]}
    alerts = {r["uid"] for r in lines(out / "leakage_review.jsonl") if r["flags"]}
    require(active <= routes and not active & alerts, "unresolved")
    require(
        not active & set(read_json(numeric.BASE / "math_development.json")),
        "development",
    )
    seen = set()
    stems = {}
    splits = Counter()

    def inspect(uid, q, answer, split):
        require(uid not in seen and key(q["prompt"]) and answer.strip(), uid)
        seen.add(uid)
        require(
            stems.setdefault(key(q["prompt"]), split) == split,
            "duplicate across splits",
        )
        if q.get("choices"):
            idx = q["answer_index"]
            require(
                type(idx) == int
                and 0 <= idx < len(q["choices"])
                and q["choices"][idx] == answer,
                uid,
            )
        splits[split] += 1

    for q in originals():
        if q["id"] in active:
            inspect(q["id"], q, q["answer_text"], q["split"])
    for q in lines(numeric.BASE / "supplement.jsonl"):
        if q["uid"] in active:
            require(q["uuid"] and q["link"] and q["line"] > 0, "source")
            inspect(q["uid"], q, q["gold"], "supplement")
    require(seen == active, "source mapping")
    for pair in lines(RC / "pairs.jsonl"):
        if pair["action"] == "REVIEW":
            require({pair["left"], pair["right"]}.isdisjoint(active), "pair")
    require(read_json(out / "approved_ids.json") == [], "no independent approval")
    draft = read_json(numeric.BASE / "draft.json")["mock_only"]
    require([r["uid"] for r in lines(out / "blind_local.jsonl")] == draft, "pilot")
    require(
        all(set(r) == {"uid", "input"} for r in lines(out / "blind_local.jsonl")),
        "blind columns",
    )
    with (out / "decisions.csv").open() as f:
        forms = list(csv.DictReader(f))
    require(
        [r["uid"] for r in forms] == draft and not any(r["decision"] for r in forms),
        "review forms",
    )
    for r in lines(out / "replayed_mock.jsonl"):
        require(r["mock"] and r["cost_usd"] is None, "mock")
        if r["status"] != "ok":
            require(r["score"] is None and r["passed"] is None, "score")
    write(
        out / "R23.json",
        dict(
            technical=len(ids),
            partitions=splits,
            approved=0,
            real_calls=0,
            status="PARTIAL",
            sha256={
                p.name: sha(p) for p in sorted(out.iterdir()) if p.name != "R23.json"
            },
        ),
    )


def build(dest: Path):
    if dest.exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        work = Path(temp) / "work"
        work.mkdir()
        for stage in (
            numeric,
            leakage,
            registry,
            controls,
            review,
            distribution,
            recovery,
        ):
            print(stage.__name__, flush=True)
            stage.run(work)
        check(work)
        work.rename(dest)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
