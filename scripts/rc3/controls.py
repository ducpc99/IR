"""R19. Replay archived mocks and probe the negative and abstention paths."""

import sqlite3, json
from pathlib import Path
from collections import Counter
from scripts.rc3.numeric import BASE, decode, Policy
from scripts.rc3.registry import score, candidates, lines, write, export, require


class Journal:
    """Persist each attempt exactly once. Resume by skipping recorded keys."""

    fields = "run_id query_id model_id model_revision configuration_id".split()

    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS log (k TEXT, attempt INTEGER, row TEXT, PRIMARY KEY(k,attempt))"
        )

    def add(self, r):
        key = json.dumps([r[x] for x in self.fields])
        row = json.dumps(r, sort_keys=True, allow_nan=False)
        n = r["attempt"]
        if type(n) != int or n < 1:
            raise ValueError("attempt")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO log VALUES(?,?,?)", (key, n, row))
            if (
                self.db.execute(
                    "SELECT row FROM log WHERE k=? AND attempt=?", (key, n)
                ).fetchone()[0]
                != row
            ):
                raise ValueError("conflicting replay")

    def results(self):
        chosen = {}
        costs = []
        for key, payload in self.db.execute("SELECT k,row FROM log ORDER BY k,attempt"):
            r = json.loads(payload)
            costs.append(r["cost_usd"])
            if key not in chosen or chosen[key]["status"] in (
                "api_error",
                "timeout",
                "truncated",
            ):
                chosen[key] = r
        return list(chosen.values()), None if None in costs else sum(costs)

    def close(self):
        self.db.close()


def negative(q):
    k = q["method"]
    if k == "quantity":
        text = "1 s" if decode(q["gold"], k)[0] == "length" else "1 m"
    elif k == "real":
        text = "1" if decode(q["gold"], k)[1] == 0 else "0"
    else:
        text = "alternative term" if q["gold"] != "alternative term" else "other term"
    r = score(q, text)
    require(
        r["passed"] is not True and r["status"] in ("ok", "review"), "negative probe"
    )
    synthetic = None
    if k == "real":
        synthetic = score(q, text, policy=Policy("exact", evidence="mock only"))[
            "passed"
        ]
        require(synthetic is False, "exact fixture")
    return dict(
        r,
        mock=True,
        response=text,
        synthetic_exact_passed=synthetic,
        independent_label=None,
    )


def run(out: Path):
    rows = list(lines(BASE / "mock_results.jsonl"))
    ids = {r["query_id"] for r in rows}
    pilot = {q["uid"]: q for q in candidates() if q["uid"] in ids}
    db = Journal(":memory:")
    try:
        for r in rows:
            status = (
                r["status"]
                if r["status"] in ("timeout", "truncated", "api_error")
                else "ok"
            )
            res = score(pilot[r["query_id"]], r["response"], status)
            require(
                all(res[k] == r[k] for k in ("status", "passed", "score")), "replay"
            )
            for _ in range(2):
                db.add(dict(r, **res, attempt=1))
        replay, cost = db.results()
    finally:
        db.close()
    require(len(replay) == len(rows) == len(ids) * 3 and cost is None, "journal")
    extra = [negative(q) for q in pilot.values() if q["origin"] == "supplement"]
    export(out / "replayed_mock.jsonl", replay)
    export(out / "negative_mock.jsonl", extra)
    write(
        out / "R19.json",
        dict(
            replayed=len(rows),
            probes=len(extra),
            reasons=Counter(r["reason"] for r in extra),
            synthetic_exact_only=sum(
                r["synthetic_exact_passed"] is False for r in extra
            ),
            independent_labels=0,
            real_calls=0,
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
