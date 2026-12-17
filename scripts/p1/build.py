"""Rebuild in a temporary directory. Never overwrite an existing release."""

import argparse, logging, tempfile, os
from pathlib import Path
from scripts.p1 import leakage, taxonomy, balance, select, pilot, verify


def build(target: Path, internal_only=False):
    parent = target.resolve().parent
    parent.mkdir(parents=True, exist_ok=True)
    external = verify.read_json(Path("reports/ducpc/R2.json"))["routerarena"]
    for name, meta in external.items():
        path = Path("data/holdouts") / f"ir-{name}.parquet"
        if internal_only and not path.exists():
            continue
        verify.require(
            path.exists() and verify.sha(path) == meta["sha256"],
            f"Missing or changed RouterArena: {name}",
        )
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        out = Path(tmp) / "run"
        for module in (leakage, taxonomy, balance, select, pilot):
            logging.info("%s", module.__name__)
            module.run(out)
        verify.verify(out)
        if internal_only:
            logging.warning("Exploratory only: verify RouterArena coverage in R2.json")
        if target.exists():
            verify.require(
                verify.read_json(target / "checksums.json")
                == verify.read_json(out / "checksums.json"),
                "different output, use a new directory",
            )
            for f, checksum in verify.read_json(out / "checksums.json").items():
                verify.require(verify.sha(target / f) == checksum, "changed file " + f)
            return
        os.rename(out, target)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", type=Path)
    p.add_argument(
        "--internal-only",
        action="store_true",
        help="Allow missing holdouts for diagnostics only",
    )
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO)
    build(args.target, args.internal_only)
