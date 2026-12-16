#!/usr/bin/env python3
"""Crawl and normalize Group 1 (Domain & Capability) datasets from Hugging Face.

Covers all 8 domain groups (A–H) in Dataset.md with difficulty stratification
(easy / medium / hard), resumable output, gated-dataset handling, fallbacks,
and unified JSONL normalization.

Examples:
    # Preview full catalog (no dependencies or network required)
    python3 scripts/crawl_domain_datasets.py --list

    # Dry-run Stage 1 (Core STEM: Math, Physics, Biology, Medicine)
    python3 scripts/crawl_domain_datasets.py --stage 1 --dry-run

    # Crawl specific domains with a per-split cap for fast prototyping
    python3 scripts/crawl_domain_datasets.py --domains math physics --max-samples 500

    # Crawl ALL Group 1 domains (A–H), skip gated repos, and merge into one JSONL
    python3 scripts/crawl_domain_datasets.py --skip-gated --merge
"""

from __future__ import annotations

import argparse
import hashlib
import inspect
import io
import json
import logging
import os
import sys
import tempfile
import time
import zipfile
from contextlib import nullcontext
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

# Ensure repository root is importable when invoked as `python3 scripts/crawl_domain_datasets.py`
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.domain_registry import (  # noqa: E402
    DATASET_BY_KEY,
    DOMAIN_DATASETS,
    DOMAIN_LABELS,
    DatasetSpec,
    filter_datasets,
)
from scripts.normalizer import InvalidPrompt, matches_row_filter, normalize_record, to_jsonable  # noqa: E402

LOGGER = logging.getLogger("domain_crawler")

STAGE_1_KEYS = [
    # Toán
    "svamp",
    "gsm8k",
    "gsm_hard",
    "hendrycks_math",
    "math_500",
    "aime_2022_2025",
    # Vật lý
    "mmlu_physics_easy",
    "sciq",
    "mmlu_college_physics",
    "ugphysics",
    "physics_yale",
    # Sinh học
    "mmlu_hs_biology",
    "mmlu_college_biology",
    "mmlu_pro_biology",
    "gpqa_diamond_biology",
    # Y tế
    "pubmedqa",
    "medmcqa",
    "mmlu_medicine",
    "medqa",
    "medxpertqa",
]


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
    )


def _is_gated_or_auth_error(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    if "gated" in name or "unauthorized" in name:
        return True
    return any(
        needle in msg
        for needle in (
            "gated dataset",
            "gated repo",
            "cannot access gated",
            "401 client error",
            "403 client error",
            "must be authenticated",
            "access to dataset",
        )
    )


def _load_dataset_compat(
    load_dataset_fn: Any,
    repo_id: str,
    config_name: Optional[str],
    split: Optional[str],
    token: Optional[str],
    trust_remote_code: bool,
) -> Any:
    """Call datasets.load_dataset safely across datasets v2.x, v3.x, and v4.x."""
    sig = inspect.signature(load_dataset_fn)
    kwargs: Dict[str, Any] = {}
    if token and "token" in sig.parameters:
        kwargs["token"] = token
    if split is not None:
        kwargs["split"] = split
    if trust_remote_code and "trust_remote_code" in sig.parameters:
        kwargs["trust_remote_code"] = True

    if config_name is not None:
        return load_dataset_fn(repo_id, config_name, **kwargs)
    return load_dataset_fn(repo_id, **kwargs)


def _with_retries(fn: Any, retries: int, base_delay: float, label: str) -> Any:
    last_exc: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            return fn()
        except Exception as exc:
            if _is_gated_or_auth_error(exc):
                raise
            last_exc = exc
            if attempt < retries:
                sleep_s = base_delay * (2 ** (attempt - 1))
                LOGGER.warning(
                    "[%s] Attempt %d/%d failed (%s). Retrying in %.1fs...",
                    label,
                    attempt,
                    retries,
                    exc,
                    sleep_s,
                )
                time.sleep(sleep_s)
    assert last_exc is not None
    raise last_exc


def _resolve_configs(
    spec: DatasetSpec,
    repo_id: str,
    get_config_names_fn: Any,
    token: Optional[str],
    retries: int,
) -> List[Optional[str]]:
    """Resolve explicit config list, dynamic 'ALL', or [None] default."""
    if spec.configs is None:
        return [None]
    if isinstance(spec.configs, list):
        return list(spec.configs)
    if spec.configs == "ALL":
        sig = inspect.signature(get_config_names_fn)
        kwargs: Dict[str, Any] = {}
        if token and "token" in sig.parameters:
            kwargs["token"] = token
        if spec.trust_remote_code and "trust_remote_code" in sig.parameters:
            kwargs["trust_remote_code"] = True

        names = _with_retries(
            lambda: get_config_names_fn(repo_id, **kwargs),
            retries=retries,
            base_delay=1.5,
            label=f"{spec.key}:configs",
        )
        filtered = []
        for cfg in names:
            low = cfg.lower()
            if any(excl.lower() in low for excl in spec.config_exclude_substrings):
                continue
            filtered.append(cfg)
        return filtered or [None]
    return [str(spec.configs)]


def _iter_json_or_jsonl_records(file_path: Path) -> Iterable[Dict[str, Any]]:
    """Yield dict records from a .json or .jsonl file."""
    text = file_path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return
    if file_path.suffix.lower() == ".jsonl":
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                yield obj
        return

    # Standard JSON file
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return
    if isinstance(obj, list):
        for item in obj:
            if isinstance(item, dict):
                yield item
    elif isinstance(obj, dict):
        # Some files wrap records in {"data": [...]} or {"questions": [...]}
        for wrapper_key in ("data", "questions", "examples", "instances", "items"):
            if isinstance(obj.get(wrapper_key), list):
                for item in obj[wrapper_key]:
                    if isinstance(item, dict):
                        yield item
                return
        yield obj


PIPELINE_VERSION = 4


def _checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class RecordWriter:
    """Write one source attempt incrementally, isolating invalid prompts."""

    def __init__(self, output, rejected, raw, min_tokens, max_tokens):
        self.limits = (min_tokens, max_tokens)
        self.reasons = Counter()
        self.lengths = Counter()
        self.answers = Counter()
        self.raw = raw
        self.output = output
        self.rejected = rejected
        self.counts = Counter()
        self.num_rejected = 0

    def write(self, spec, row, repo_id, config_name, split_name, index, source_file=None):
        if self.raw:
            raw = dict(repo_id=repo_id, config=config_name, split=split_name,
                       source_file=source_file, row=to_jsonable(row))
            self.raw.write(json.dumps(raw, ensure_ascii=False) + "\n")
        try:
            rec = normalize_record(spec, row, repo_id, config_name, split_name, index, source_file, *self.limits)
        except InvalidPrompt as exc:
            self.num_rejected += 1
            self.reasons[str(exc)] += 1
            issue = dict(repo_id=repo_id, config=config_name, split=split_name,
                         index=index, source_file=source_file, reason=str(exc))
            self.rejected.write(json.dumps(issue, ensure_ascii=False) + "\n")
            return False
        self.output.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.counts[rec["difficulty"]] += 1
        self.lengths[rec["prompt_tokens"]] += 1
        self.answers[rec["answer_status"]] += 1
        return True


def _crawl_via_hf_snapshot(
    writer: RecordWriter,
    spec: DatasetSpec,
    repo_id: str,
    target_dir: Path,
    token: Optional[str],
    max_samples: Optional[int],
) -> Tuple[List[str], List[str]]:
    """Fallback downloader using huggingface_hub.snapshot_download for raw JSON/JSONL repos."""
    from huggingface_hub import snapshot_download

    raw_dir = target_dir / "raw_snapshot"
    snapshot_download(
        repo_id=repo_id,
        repo_type="dataset",
        local_dir=str(raw_dir),
        token=token,
        allow_patterns=["*.json", "*.jsonl"],
    )

    source_files: List[str] = []
    for data_file in sorted(raw_dir.rglob("*")):
        if not data_file.is_file() or data_file.suffix.lower() not in {".json", ".jsonl"}:
            continue
        rel_parts = data_file.relative_to(raw_dir).parts
        if any(part.startswith(".") for part in rel_parts):
            continue
        rel_name = str(data_file.relative_to(raw_dir))
        low = rel_name.lower()
        # Skip metadata/config/answer-only helper manifests
        if any(skip in low for skip in ("readme", "dataset_info", "package.json", "tsconfig", "possible_answer")):
            continue
        file_count = 0
        for idx, row in enumerate(_iter_json_or_jsonl_records(data_file)):
            if not matches_row_filter(row, spec.row_filter):
                continue
            if not writer.write(
                spec=spec,
                row=row,
                repo_id=repo_id,
                config_name=data_file.stem,
                split_name="snapshot",
                index=idx,
                source_file=rel_name,
            ):
                continue
            file_count += 1
            if max_samples is not None and file_count >= max_samples:
                break
        if file_count > 0:
            source_files.append(rel_name)

    return source_files, ["snapshot"]


def _crawl_via_github_zip(
    writer: RecordWriter,
    spec: DatasetSpec,
    github_url: str,
    target_dir: Path,
    max_samples: Optional[int],
) -> Tuple[List[str], List[str]]:
    """Fallback downloader fetching a public GitHub repo archive (.zip) and parsing JSON/JSONL."""
    import requests

    clean_url = github_url.rstrip("/")
    zip_bytes: Optional[bytes] = None
    for branch in ("main", "master"):
        archive_url = f"{clean_url}/archive/refs/heads/{branch}.zip"
        resp = requests.get(archive_url, timeout=60)
        if resp.status_code == 200:
            zip_bytes = resp.content
            break
    if zip_bytes is None:
        raise RuntimeError(f"Could not download GitHub archive from {clean_url}")

    raw_dir = target_dir / "raw_github"
    raw_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        zf.extractall(raw_dir)

    source_files: List[str] = []
    for data_file in sorted(raw_dir.rglob("*")):
        if not data_file.is_file() or data_file.suffix.lower() not in {".json", ".jsonl"}:
            continue
        rel_name = str(data_file.relative_to(raw_dir))
        low = rel_name.lower()
        if any(skip in low for skip in ("package.json", "tsconfig", "config.json", "schema")):
            continue
        file_count = 0
        for idx, row in enumerate(_iter_json_or_jsonl_records(data_file)):
            if not matches_row_filter(row, spec.row_filter):
                continue
            if not writer.write(
                spec=spec,
                row=row,
                repo_id=github_url,
                config_name=data_file.stem,
                split_name="github",
                index=idx,
                source_file=rel_name,
            ):
                continue
            file_count += 1
            if max_samples is not None and file_count >= max_samples:
                break
        if file_count > 0:
            source_files.append(rel_name)

    return source_files, ["github"]


def _crawl_cached(writer, spec, repo_id, target_dir, max_samples, cache):
    """Read unsharded Hugging Face Arrow splits offline, retaining original row indices."""
    import pyarrow as pa

    sources = {}
    for info in cache.glob("*/*/*/*/dataset_info.json"):
        meta = json.loads(info.read_text(encoding="utf-8"))
        if not any(url.startswith(f"hf://datasets/{repo_id}@") for url in meta.get("download_checksums") or {}):
            continue
        cfg = meta["config_name"]
        if cfg in sources:
            raise ValueError(f"Ambiguous cached revisions for {repo_id}/{cfg}")
        sources[cfg] = (info.parent, meta)
    if not sources:
        raise ValueError(f"No cached Arrow files for {repo_id}")
    configs = _resolve_configs(spec, repo_id, lambda repo: sorted(sources), None, 1)
    done, seen = [], []
    for cfg in configs:
        folder, meta = sources[cfg or "default"]
        kept = 0
        for split in spec.splits or list(meta["splits"]):
            path = folder / f"{meta['dataset_name']}-{split}.arrow"
            table = pa.ipc.open_stream(str(path)).read_all()
            if len(table) != meta["splits"][split]["num_examples"]:
                raise ValueError(f"Incomplete Arrow split {path}")
            if split not in seen:
                seen.append(split)
            n = 0
            for i, row in enumerate(_arrow_rows(table)):
                if matches_row_filter(row, spec.row_filter) and writer.write(spec, row, repo_id, cfg, split, i):
                    n += 1
                    if max_samples and n >= max_samples:
                        break
            if spec.splits and not n:
                raise ValueError(f"Empty required split {split}")
            kept += n
        if kept:
            done.append(cfg or "default")
    return done, seen


def _arrow_rows(table):
    for batch in table.to_batches(max_chunksize=512):
        yield from batch.to_pylist()


def _crawl_single_repo_hf(
    writer: RecordWriter,
    spec: DatasetSpec,
    repo_id: str,
    target_dir: Path,
    token: Optional[str],
    max_samples: Optional[int],
    retries: int,
    delay: float,
) -> Tuple[List[str], List[str]]:
    """Download all configured configs & splits from a Hugging Face dataset repo."""
    from datasets import DatasetDict, get_dataset_config_names, load_dataset

    configs = _resolve_configs(spec, repo_id, get_dataset_config_names, token, retries)
    configs_done: List[str] = []
    splits_seen: List[str] = []

    for cfg in configs:
        # Load all splits at once (or only requested splits)
        loaded = _with_retries(
            lambda c=cfg: _load_dataset_compat(
                load_dataset_fn=load_dataset,
                repo_id=repo_id,
                config_name=c,
                split=None,
                token=token,
                trust_remote_code=spec.trust_remote_code,
            ),
            retries=retries,
            base_delay=2.0,
            label=f"{spec.key}:{cfg or 'default'}",
        )
        if isinstance(loaded, DatasetDict):
            split_items = list(loaded.items())
        else:
            split_items = [("train", loaded)]
        if spec.splits:
            missing = set(spec.splits) - {name for name, _ in split_items}
            if missing:
                raise ValueError(f"{repo_id}/{cfg} missing splits: {sorted(missing)}")
            split_items = [(name, ds) for name, ds in split_items if name in spec.splits]
        cfg_rows = 0
        for split_name, ds in split_items:
            if split_name not in splits_seen:
                splits_seen.append(split_name)
            kept_in_split = 0
            for idx, row in enumerate(ds):
                if not isinstance(row, dict):
                    continue
                if not matches_row_filter(row, spec.row_filter):
                    continue
                if not writer.write(
                    spec=spec,
                    row=row,
                    repo_id=repo_id,
                    config_name=cfg,
                    split_name=split_name,
                    index=idx,
                ):
                    continue
                kept_in_split += 1
                cfg_rows += 1
                if max_samples is not None and kept_in_split >= max_samples:
                    break
            if spec.splits and not kept_in_split:
                raise ValueError(f"{repo_id}/{cfg} empty requested split: {split_name}")
        if cfg_rows > 0:
            configs_done.append(cfg or "default")
        if delay > 0 and len(configs) > 1:
            time.sleep(delay)

    return configs_done, splits_seen


def crawl_dataset(
    spec: DatasetSpec,
    output_dir: Path,
    token: Optional[str],
    max_samples: Optional[int],
    overwrite: bool,
    save_raw: bool,
    retries: int,
    delay: float,
    min_tokens: int = 1,
    max_tokens: int = 131072,
    arrow_cache: Optional[Path] = None,
) -> Dict[str, Any]:
    """Download, normalize, and write a single DatasetSpec to disk."""
    target_dir = output_dir / spec.domain / spec.key
    meta_path = target_dir / "metadata.json"
    jsonl_path = target_dir / "normalized.jsonl"

    signature = dict(version=PIPELINE_VERSION, spec=asdict(spec),
                     min_tokens=min_tokens, max_tokens=max_tokens,
                     max_samples=max_samples, save_raw=save_raw)
    if not arrow_cache and not overwrite and meta_path.exists() and jsonl_path.exists():
        try:
            existing = json.loads(meta_path.read_text(encoding="utf-8"))
            if (existing.get("status") == "ok" and existing.get("num_records", 0) > 0
                    and existing.get("request") == signature
                    and existing.get("sha256") == _checksum(jsonl_path)
                    and (not save_raw or existing.get("raw_sha256") ==
                         _checksum(target_dir / "raw.jsonl"))):
                LOGGER.info("[SKIP] %s verified cache", spec.key)
                return existing
        except (OSError, ValueError, AttributeError, TypeError):
            LOGGER.warning("Invalid cache for %s, rebuilding", spec.key)

    target_dir.mkdir(parents=True, exist_ok=True)
    errors: List[str] = []
    used_source = None
    configs_done, splits_done = [], []
    gated_blocked = False
    diff_counts = Counter()
    num_rejected = 0
    reasons, lengths, answers = Counter(), Counter(), Counter()
    # Archive downloads lack trustworthy split names. Never bypass required splits.
    attempts = []
    for repo in [spec.repo_id, *spec.fallback_repos]:
        attempts.append((repo, _crawl_single_repo_hf,
                         dict(repo_id=repo, token=token, retries=retries, delay=delay)))
        if spec.snapshot_fallback and not spec.splits:
            attempts.append((repo + " (snapshot)", _crawl_via_hf_snapshot,
                             dict(repo_id=repo, token=token)))
    if spec.github_fallback and not spec.splits:
        attempts.append((spec.github_fallback, _crawl_via_github_zip,
                         dict(github_url=spec.github_fallback)))

    if arrow_cache:
        attempts = [(spec.repo_id, _crawl_cached, dict(cache=arrow_cache, repo_id=spec.repo_id))]
    with tempfile.TemporaryDirectory(dir=target_dir) as tmp:
        staging = Path(tmp)
        normalized = staging / "normalized.jsonl"
        rejected = staging / "rejected.jsonl"
        blocked = set()
        with rejected.open("w", encoding="utf-8") as rejects:
            for source, loader, kwargs in attempts:
                if kwargs.get("repo_id") in blocked:
                    continue
                LOGGER.info("[FETCH] %s <- %s", spec.key, source)
                raw_file = (staging / "raw.jsonl").open("w", encoding="utf-8") if save_raw else nullcontext()
                with normalized.open("w", encoding="utf-8") as out, raw_file as raw:
                    writer = RecordWriter(out, rejects, raw, min_tokens, max_tokens)
                    try:
                        configs, splits = loader(
                            writer=writer, spec=spec, target_dir=staging,
                            max_samples=max_samples, **kwargs)
                    except Exception as exc:
                        if _is_gated_or_auth_error(exc):
                            gated_blocked = True
                            blocked.add(source)
                            errors.append(f"{source}: GATED/AUTH error, check access and HF_TOKEN")
                        else:
                            errors.append(f"{source}: {type(exc).__name__}: {exc}")
                        LOGGER.warning("%s", errors[-1])
                        continue
                    finally:
                        num_rejected += writer.num_rejected
                        reasons.update(writer.reasons)
                if not writer.counts:
                    errors.append(f"{source}: no valid records")
                    continue
                used_source = source
                configs_done, splits_done = configs, splits
                diff_counts = writer.counts
                lengths, answers = writer.lengths, writer.answers
                normalized.replace(jsonl_path)
                if save_raw:
                    (staging / "raw.jsonl").replace(target_dir / "raw.jsonl")
                break
        rejected.replace(target_dir / "rejected.jsonl")
    num_records = sum(diff_counts.values())
    now_iso = datetime.now(timezone.utc).isoformat()

    if num_records:
        status = "ok"
        LOGGER.info(
            "[DONE] %-24s %6d records | diff=%s | source=%s",
            spec.key,
            num_records,
            dict(diff_counts),
            used_source,
        )
    else:
        status = "gated_skipped" if gated_blocked else "failed"
        LOGGER.error("[FAIL] %-24s status=%s | %s", spec.key, status, " ; ".join(errors))

    meta = {
        "key": spec.key,
        "name": spec.name,
        "domain": spec.domain,
        "subdomain": spec.subdomain,
        "default_difficulty": spec.difficulty,
        "task_type": spec.task_type,
        "status": status,
        "source_used": used_source,
        "configs_downloaded": configs_done,
        "splits_downloaded": splits_done,
        "num_records": num_records,
        "difficulty_breakdown": dict(diff_counts),
        "max_samples_per_split": max_samples,
        "request": signature,
        "sha256": _checksum(jsonl_path) if num_records else None,
        "raw_sha256": _checksum(target_dir / "raw.jsonl") if num_records and save_raw else None,
        "num_rejected": num_rejected,
        "quality": {
            "rejection_reasons": dict(reasons),
            "answer_status": dict(answers),
            "missing_answer_rate": answers["missing"] / num_records if num_records else None,
            "prompt_token_histogram": dict(sorted(lengths.items())),
        },
        "output_file": str(jsonl_path.relative_to(output_dir)) if num_records else None,
        "errors": errors,
        "updated_at": now_iso,
    }
    with tempfile.TemporaryDirectory(dir=target_dir) as tmp:
        staged_meta = Path(tmp) / meta_path.name
        staged_meta.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        staged_meta.replace(meta_path)
    return meta


def merge_normalized_datasets(
    output_dir: Path,
    dedupe: bool = True,
    require_metadata: bool = False,
) -> Dict[str, Any]:
    """Merge verified outputs, preferring evaluation splits and then specific domains."""
    merged_path = output_dir / "all_normalized.jsonl"
    files = []
    skipped = []
    for path in output_dir.glob("*/*/normalized.jsonl"):
        meta_path = path.with_name("metadata.json")
        if require_metadata or meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                meta = {}
            if (not isinstance(meta, dict) or meta.get("status") != "ok"
                    or not isinstance(meta.get("request"), dict)
                    or meta.get("request", {}).get("version") != PIPELINE_VERSION
                    or meta.get("sha256") != _checksum(path)):
                skipped.append(str(path))
                LOGGER.warning("Skipping failed, outdated or damaged dataset: %s", path)
                continue
        files.append(path)
    files.sort(key=lambda path: (path.parent.parent.name == "chemistry_stem", str(path)))

    def records():
        for path in files:
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        yield json.loads(line)

    def fingerprint(rec):
        prompt = rec["prompt"]
        if rec.get("task_type") not in {"code_gen", "swe", "tool_use"} and "`" not in prompt:
            prompt = " ".join(prompt.split())
        key = json.dumps([prompt, rec.get("choices")], ensure_ascii=False)
        return hashlib.sha256(key.encode("utf-8")).digest()

    # Store only the best split rank per input. A second pass avoids buffering rows.
    priority = {"test": 3, "eval": 3, "evaluation": 3, "validation": 2, "dev": 2, "train": 0}

    def rank(rec):
        return (priority.get(str(rec.get("split")).lower(), 1), rec.get("dataset") == "math_500")

    winners = {}
    if dedupe:
        for rec in records():
            key = fingerprint(rec)
            winners[key] = max(winners.get(key, (-1, False)), rank(rec))

    total_written = total_dupes = 0
    by_domain = Counter()
    by_difficulty = Counter()
    with tempfile.TemporaryDirectory(dir=output_dir) as tmp:
        staged = Path(tmp) / merged_path.name
        with staged.open("w", encoding="utf-8") as out_fh:
            for rec in records():
                if dedupe:
                    key = fingerprint(rec)
                    if winners.get(key) != rank(rec):
                        total_dupes += 1
                        continue
                    del winners[key]
                out_fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                total_written += 1
                by_domain[rec.get("domain", "unknown")] += 1
                by_difficulty[rec.get("difficulty", "unknown")] += 1
        staged.replace(merged_path)

    summary = {
        "merged_file": str(merged_path),
        "skipped_files": skipped,
        "total_written": total_written,
        "duplicates_removed": total_dupes,
        "by_domain": dict(by_domain),
        "by_difficulty": dict(by_difficulty),
    }
    LOGGER.info(
        "[MERGE] Wrote %d records (%d duplicates skipped) -> %s",
        total_written,
        total_dupes,
        merged_path,
    )
    return summary


def print_catalog(specs: Sequence[DatasetSpec]) -> None:
    """Pretty-print the selected datasets grouped by domain."""
    grouped: Dict[str, List[DatasetSpec]] = defaultdict(list)
    for spec in specs:
        grouped[spec.domain].append(spec)

    print(f"\nTotal selected datasets: {len(specs)}")
    for domain_key, domain_title in DOMAIN_LABELS.items():
        items = grouped.get(domain_key, [])
        if not items:
            continue
        print(f"\n=== {domain_title} ({len(items)} datasets) ===")
        print(f"{'Key':<26} {'Diff':<8} {'Gated':<6} {'Repo ID':<46} {'Configs'}")
        print("-" * 110)
        for s in items:
            gated_str = "YES" if s.gated else "-"
            cfg_str = (
                "ALL"
                if s.configs == "ALL"
                else (", ".join(s.configs[:3]) + ("..." if len(s.configs) > 3 else "") if isinstance(s.configs, list) else "default")
            )
            print(f"{s.key:<26} {s.difficulty:<8} {gated_str:<6} {s.repo_id:<46} {cfg_str}")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Crawl and normalize Group 1 (Domain & Capability A–H) LLM datasets.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all matching datasets in the registry and exit.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show download plan without contacting Hugging Face or writing files.",
    )
    parser.add_argument(
        "--stage",
        choices=["1", "all"],
        default=None,
        help="Preset selection: '1' = Core STEM (Stage 1 of Dataset.md), 'all' = all A–H groups.",
    )
    parser.add_argument(
        "--domains",
        nargs="+",
        choices=list(DOMAIN_LABELS.keys()),
        default=None,
        help="Filter by one or more domain groups.",
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=None,
        help="Filter by specific dataset keys (use --list to inspect valid keys).",
    )
    parser.add_argument(
        "--difficulties",
        nargs="+",
        choices=["easy", "medium", "hard"],
        default=None,
        help="Filter by canonical difficulty tier.",
    )
    parser.add_argument(
        "--skip-gated",
        action="store_true",
        help="Skip gated Hugging Face datasets (GPQA, LAB-Bench, HLE, WildGuardMix).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / "data" / "domain",
        help="Output root directory (default: data/domain).",
    )
    parser.add_argument(
        "--max-samples",
        type=int,
        default=None,
        help="Optional cap on records saved per (config, split) — useful for quick prototyping.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Re-download datasets even if already present with status='ok'.",
    )
    parser.add_argument(
        "--save-raw",
        action="store_true",
        help="Also save raw unnormalized rows to raw.jsonl alongside normalized.jsonl.",
    )
    parser.add_argument(
        "--merge",
        action="store_true",
        help="Merge all verified normalized.jsonl files into <output-dir>/all_normalized.jsonl after crawling.",
    )
    parser.add_argument(
        "--no-dedupe",
        action="store_true",
        help="Disable prompt deduplication during --merge.",
    )
    parser.add_argument(
        "--hf-token",
        type=str,
        default=None,
        help="Hugging Face access token (defaults to HF_TOKEN or HUGGING_FACE_HUB_TOKEN env var).",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Number of retries per HF API call on transient errors (default: 3).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="Delay in seconds between multi-config requests (default: 0.2).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    parser.add_argument("--arrow-cache", type=Path, help="Rebuild from local Hugging Face Arrow files only")
    parser.add_argument("--min-tokens", type=int, default=1, help="Minimum lexical tokens per prompt")
    parser.add_argument("--max-tokens", type=int, default=131072, help="Maximum lexical tokens per prompt")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    _setup_logging(args.verbose)

    if not 1 <= args.min_tokens <= args.max_tokens:
        parser.error("Expected 1 <= min-tokens <= max-tokens")
    if args.max_samples is not None and args.max_samples < 1:
        parser.error("--max-samples must be positive")
    if args.retries < 1:
        parser.error("--retries must be positive")

    # Validate explicit dataset keys early
    if args.datasets:
        unknown = [k for k in args.datasets if k not in DATASET_BY_KEY]
        if unknown:
            parser.error(f"Unknown dataset key(s): {', '.join(unknown)}. Run with --list to see valid keys.")

    selected_keys: Optional[List[str]] = list(args.datasets) if args.datasets else None
    if args.stage == "1":
        selected_keys = STAGE_1_KEYS if selected_keys is None else [k for k in selected_keys if k in STAGE_1_KEYS]

    specs = [] if selected_keys == [] else filter_datasets(
        domains=args.domains,
        keys=selected_keys,
        difficulties=args.difficulties,
        skip_gated=args.skip_gated,
    )

    if args.list or args.dry_run:
        print_catalog(specs)
        if args.dry_run:
            print(f"\n[DRY RUN] Output directory : {args.output_dir}")
            print(f"[DRY RUN] Max samples/split: {args.max_samples or 'unlimited'}")
            print(f"[DRY RUN] Merge after crawl: {args.merge}")
            print(f"[DRY RUN] Total datasets   : {len(specs)}")
        return 0

    if not specs:
        LOGGER.warning("No datasets matched the provided filters.")
        return 0

    # Verify required runtime dependencies before starting downloads
    try:
        import datasets  # noqa: F401
        import huggingface_hub  # noqa: F401
    except ModuleNotFoundError as exc:
        LOGGER.error(
            "Missing required dependency '%s'. Install dependencies first:\n"
            "  pip install -r requirements.txt",
            exc.name,
        )
        return 1

    token = args.hf_token or os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    results: List[Dict[str, Any]] = []
    started_at = datetime.now(timezone.utc).isoformat()
    for idx, spec in enumerate(specs, start=1):
        LOGGER.info("(%d/%d) Processing %s [%s | %s]", idx, len(specs), spec.key, spec.domain, spec.difficulty)
        meta = crawl_dataset(
            spec=spec,
            output_dir=args.output_dir,
            token=token,
            max_samples=args.max_samples,
            overwrite=args.overwrite,
            save_raw=args.save_raw,
            retries=args.retries,
            delay=args.delay,
            min_tokens=args.min_tokens,
            max_tokens=args.max_tokens,
            arrow_cache=args.arrow_cache,
        )
        results.append(meta)

    merge_summary = None
    if args.merge:
        merge_summary = merge_normalized_datasets(
            output_dir=args.output_dir,
            dedupe=not args.no_dedupe,
            require_metadata=True,
        )

    status_counts = Counter(r["status"] for r in results)
    total_records = sum(r.get("num_records", 0) for r in results)
    manifest = {
        "started_at": started_at,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "total_datasets_attempted": len(results),
        "status_summary": dict(status_counts),
        "total_records": total_records,
        "merge_summary": merge_summary,
        "datasets": results,
    }
    quality = {r["key"]: dict(status=r["status"], accepted=r["num_records"],
                              rejected=r["num_rejected"], difficulty=r["difficulty_breakdown"],
                              **r["quality"]) for r in results}
    (args.output_dir / "quality_report.json").write_text(
        json.dumps(quality, indent=2, ensure_ascii=False), encoding="utf-8")
    manifest_path = args.output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    LOGGER.info("=" * 72)
    LOGGER.info(
        "FINISHED | status=%s | total_records=%d | manifest=%s",
        dict(status_counts),
        total_records,
        manifest_path,
    )
    return 0 if status_counts.get("failed", 0) == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
