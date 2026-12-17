"""Generate train-only pilot, nested probes, and isolated, deterministic mock results."""

from pathlib import Path
from collections import Counter, defaultdict
from fractions import Fraction
import json, sys
from scripts.p1.leakage import write, export
from scripts.p1.balance import stratify
from scripts.p1.evaluation import grade, render, VERSION, reference
from scripts.screen_training import rows

MODEL_FIELDS = "model_id model_family model_revision parameter_count active_parameters quantization provider serving_config context_length configuration_id".split()
RESULT_FIELDS = "run_id query_id model_id model_revision configuration_id response status passed score input_tokens output_tokens reasoning_tokens latency_ms ttft_ms tpot_ms cost_usd evaluator_id evaluator_version price_snapshot_id timestamp".split()


def source_row(q):
    return dict(q, id=q["query_id"], answer_text=q["reference_answer"])


def cost(inputs, outputs, rate_in, rate_out):
    if None in (inputs, outputs, rate_in, rate_out):
        return None
    if min(inputs, outputs, rate_in, rate_out) < 0:
        raise ValueError()
    return (inputs * rate_in + outputs * rate_out) / 1_000_000


def result(q, model, text, status="ok"):
    rec = dict.fromkeys(RESULT_FIELDS)
    rec.update(
        query_id=q["query_id"],
        evaluator_id=q["evaluator_id"],
        evaluator_version=VERSION,
        response=text,
        **{k: model[k] for k in ("model_id", "model_revision", "configuration_id")},
    )
    rec.update(grade(source_row(q), text, status))
    return rec


def request(q):
    return render(q["prompt"], q["choices"], q["task_type"])


def allocate(records):
    """30 per domain; start with distinct boundary cases, then rotate sources."""
    pools = defaultdict(list)
    for q in records:
        if q["split"] == "train":
            pools[q["domain"]].append(q)
    pilot = []
    probes = []
    for d, pool in sorted(pools.items()):
        seq = stratify(pool, ("source", "evaluator_id"))
        selected = {}
        for check in (
            lambda q: q["number_of_choices"] == 3,
            lambda q: q["number_of_choices"] == 10,
            lambda q: (q["answer_index"] or 0) > 3,
            lambda q: q["task_type"] == "boxed_math",
        ):
            v = next((q for q in seq if check(q)), None)
            if v:
                selected[v["query_id"]] = v
        for q in seq:
            if len(selected) >= 30:
                break
            selected[q["query_id"]] = q
        pilot.extend(selected.values())
        probes.extend([q for q in seq if q["query_id"] not in selected][:20])
    return pilot, stratify(probes, ("domain",), 77)


def mock(pilot, out):
    out.mkdir(parents=True, exist_ok=True)
    models = [
        dict(
            dict.fromkeys(MODEL_FIELDS),
            mock=True,
            model_id=name,
            model_family="mock",
            configuration_id="mock-c",
            model_revision="v0",
        )
        for name in ("oracle_mock", "fault_mock")
    ]
    export(out / "models.jsonl", models)
    simulated = []
    matrix = {}
    for i, q in enumerate(pilot):
        prompt = request(q)
        if prompt != request(
            dict(
                q,
                reference_answer="POISON",
                answer_index=-1,
                query_id="X",
                source="HIDDEN",
            )
        ):
            raise ValueError("leak")
        kind = q["task_type"]
        g = reference(source_row(q), kind)
        if kind == "choice":
            good, bad = chr(65 + g), chr(65 + (g + 1) % len(q["choices"]))
        elif kind == "label":
            good, bad = g, "yes" if g != "yes" else "no"
        else:
            good, bad = str(g), str(g + 1)
        uid = q["query_id"]
        matrix[uid] = {}
        for j, m in enumerate(models):
            status = (
                ("ok", "timeout", "truncated", "api_error", "ok")[i % 5] if j else "ok"
            )
            response = (
                good
                if not j
                else ("??" if i % 5 == 4 else bad) if status == "ok" else None
            )
            rec = result(q, m, response, status)
            expected = True if j == 0 else False if i % 5 == 0 else None
            if rec["passed"] is not expected:
                raise ValueError(uid)
            rec.update(mock=True, run_id=f"mock-{i}-{j}")
            matrix[uid][m["model_id"]] = rec["passed"]
            simulated.append(rec)
    export(out / "results.jsonl", simulated)
    write(out / "matrix.json", matrix)
    return Counter(r["status"] for r in simulated)


def run(out: Path, small=False):
    pilot, probes = allocate(rows(out / "queries.jsonl"))
    if small:
        pilot = pilot[:10]
    if not small and (len(pilot) != 150 or len(probes) != 100):
        raise ValueError("sample size")
    counts = mock(pilot, out / "mock")
    export(
        out / "pilot_requests.jsonl",
        (dict(query_id=q["query_id"], input=request(q)) for q in pilot),
    )
    write(
        out / "pilot.json",
        dict(
            seed=42,
            ids=[q["query_id"] for q in pilot],
            probe_seed=77,
            probe_order=[q["query_id"] for q in probes],
        ),
    )
    write(
        out / "R6.json",
        dict(
            n=len(pilot),
            source=Counter(q["source"] for q in pilot),
            domain=Counter(q["domain"] for q in pilot),
            mock=counts,
            probes=len(probes),
            model_fields=MODEL_FIELDS,
            result_fields=RESULT_FIELDS,
        ),
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--small" in sys.argv)
