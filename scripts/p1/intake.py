"""Separate inventory of open questions, never consumed by the release builder."""

import json, sys
from collections import Counter
from pathlib import Path
from scripts.p1.leakage import norm, template, originals, write, export, digest
from scripts.p1.taxonomy import flag


def inspect(folder: Path, out: Path):
    data = originals()
    current = {norm(r["prompt"]) for r in data}
    patterns = {template(r["prompt"]) for r in data}
    records = []
    sources = {}
    for f in sorted(folder.glob("*.part")):
        start = 0 if f.stem == "vendor" else int(f.stem)
        sources[str(start)] = digest(f)
        for line in f.read_bytes().splitlines()[int(start != 0) : -1]:
            r = json.loads(line)
            if (
                r["metadata"]["question_format"] != "OpenQ"
                or r["license"] != "CC BY-SA 4.0"
            ):
                raise ValueError(r["uuid"])
            q = (
                next(m["content"] for m in r["messages"] if m["role"] == "user")
                .partition("\n\n")[2]
                .strip()
            )
            if not q:
                raise ValueError("missing prompt")
            records.append(
                dict(
                    uid=r["uuid"],
                    topic=r["metadata"]["topic"],
                    subdomain=r["metadata"]["subtopic"],
                    exact=norm(q) in current,
                    template=template(q) in patterns,
                    flags=flag(dict(id=r["uuid"], prompt=q, choices=[])),
                    status="QUARANTINE_NO_INDEPENDENT_GOLD",
                )
            )
    if len(set(r["uid"] for r in records)) != len(records):
        raise ValueError("duplicate range")
    export(out / "external_inventory.jsonl", records)
    write(
        out / "intake.json",
        dict(
            repo="nvidia/Nemotron-SFT-Science-v2",
            file="vendor.jsonl",
            revision="4fc66ae8ebca85ae373c2cea343afa7108085e18",
            bytes_per_range=4194304,
            sha256_by_offset=sources,
            topic=Counter(r["topic"] for r in records),
            exact=sum(r["exact"] for r in records),
            template=sum(r["template"] for r in records),
            accepted=0,
        ),
    )


if __name__ == "__main__":
    inspect(Path(sys.argv[1]), Path(sys.argv[2]))
