"""R14. Isolated mock only, plus separate probability and priority review queues."""

import csv
from pathlib import Path
from collections import Counter, defaultdict
from scripts.rc2.source import RC, lines, read_json, write, export, rank, require
from scripts.rc2.grading import evaluate
from scripts.p1.pilot import request, result, reference, source_row, RESULT_FIELDS


def render_new(r):
    instruction = {
        "quantity": "Return only the final value followed by a space and its unit.",
        "real": "Return only the final number.",
        "term": "Return only the short answer, preserving case.",
        "set": "Return only the finite set using escaped braces.",
    }
    return r["prompt"] + "\n" + instruction[r["method"]]


def draw(rows, key, n, salt):
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    for k, p in sorted(groups.items()):
        a = sorted(p, key=lambda r: rank(r["uid"], salt))[:n]
        for r in a:
            yield r, k, len(a), len(p)


def form(path, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "uid stratum n N inclusion_probability reviewer context answer evidence rights duplicate decision notes".split()
        )
        for r, k, n, N in rows:
            w.writerow([r["uid"], k, n, N, n / N] + [""] * 8)


def simulate(q, j, i):
    old = "query_id" in q
    model = dict(
        model_id="mock-" + str(j),
        model_revision="fixture",
        configuration_id="mock-only",
    )
    status = ("timeout", "truncated", "api_error")[i % 3] if j == 2 else "ok"
    text = None
    if old:
        g = reference(source_row(q), q["task_type"])
        if j == 0:
            text = chr(65 + g) if q["choices"] else str(g)
        if j == 1:
            text = (
                chr(65 + (g + 1) % len(q["choices"]))
                if q["choices"]
                else "Answer: 1\nAnswer: 2"
            )
        row = result(q, model, text, status)
    else:
        if j == 0:
            text = q["gold"]
        if j == 1:
            text = "Answer: 1\nAnswer: 2"
        status, passed = (
            evaluate(q["gold"], text, q["method"]) if status == "ok" else (status, None)
        )
        row = dict.fromkeys(RESULT_FIELDS)
        row.update(
            **model,
            query_id=q["uid"],
            response=text,
            status=status,
            passed=passed,
            score=None if passed is None else int(passed),
            evaluator_id=q["method"],
            evaluator_version="RC2"
        )
    return dict(row, run_id="RC2-MOCK", mock=True)


def run(out: Path):
    plan = read_json(RC / "pilot.json")
    old = {
        r["query_id"]: r
        for r in lines(RC / "queries.jsonl")
        if r["query_id"] in set(plan["ids"])
    }
    new = list(lines(out / "supplement.jsonl"))
    recovered = list(lines(out / "restored.jsonl"))
    picks = list(draw(new, lambda r: r["topic"], 30, "pilot-draft"))
    form(out / "priority.csv", picks)
    form(
        out / "survey_first.csv",
        draw(lines(out / "survey.jsonl"), lambda r: r["topic"], 15, "survey-first"),
    )
    form(
        out / "audit_new.csv",
        draw(new, lambda r: r["topic"] + "/" + r["method"], 15, "audit-new"),
    )
    form(
        out / "audit_restore.csv",
        draw(
            (r for r in recovered if not r["development"]),
            lambda r: r["uid"].split(":")[0] + "/" + r["method"],
            80,
            "audit-old",
        ),
    )
    draft = [r["uid"] for r, *_ in picks]
    ids = plan["ids"] + draft
    require(
        len(ids) == len(set(ids)) and not set(ids) & set(plan["probe_order"]),
        "probe overlap",
    )
    write(
        out / "draft.json",
        dict(
            approved=[],
            mock_only=ids,
            connectivity_pending=[
                r["uid"]
                for r, *_ in draw(
                    [r for r, *_ in picks], lambda r: r["topic"], 5, "connect"
                )
            ],
        ),
    )
    queries = [old[k] for k in plan["ids"]] + [r for r, *_ in picks]
    inputs = []
    rows = []
    for i, q in enumerate(queries):
        renderer = request if "query_id" in q else render_new
        prompt = renderer(q)
        require(
            prompt
            == renderer(
                dict(
                    q,
                    gold="SECRET",
                    reference_answer="SECRET",
                    answer_index=-1,
                    link="SECRET",
                    uuid="SECRET",
                )
            ),
            "gold",
        )
        inputs.append(dict(input=prompt))
        rows.extend(simulate(q, j, i) for j in range(3))
    export(out / "mock_inputs.jsonl", inputs)
    export(out / "mock_results.jsonl", rows)
    write(
        out / "R14.json",
        dict(
            real_calls=0,
            approved=0,
            mock_queries=len(inputs),
            mock_rows=len(rows),
            mock_status=Counter(r["status"] for r in rows),
            draft=Counter(r["topic"] for r, *_ in picks),
            forms={
                f.stem: len(f.read_text().splitlines()) - 1
                for f in sorted(out.glob("*.csv"))
            },
        ),
    )


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
