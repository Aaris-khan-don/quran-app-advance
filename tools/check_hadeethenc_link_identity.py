#!/usr/bin/env python3
"""Regress real multi-variant HadeethEnc entries using only pinned local source files."""
from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path

from hadeethenc_core_links import (
    CORE_IDS, resolve_core_links, resolve_global_identity_links,
    resolve_repeated_exact_links, verified_candidates,
)

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "source-vault" / "hadith" / "open-hadith-data"


def core_text(collection: str, number: str) -> str:
    inventory = json.loads((CORE / "SOURCE.json").read_text(encoding="utf-8"))
    path = CORE / inventory["collections"][collection]["vocalized"]["local"]
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as source:
        for row in csv.reader(source, strict=True):
            if row and row[0].strip() == number:
                return row[1]
    raise AssertionError(f"Pinned regression record missing: {collection}:{number}")


def link_one(collection: str, number: str, source_id: str, candidates: dict) -> tuple:
    selected = {
        key: [row for row in rows if row["hadeethenc_id"] == source_id]
        for key, rows in candidates.items()
        if key[0] == collection
        and any(row["hadeethenc_id"] == source_id for row in rows)
    }
    assert selected, ("Official candidate missing", collection, source_id)
    assert any(
        "reference-crosswalk" in row.get("collection_evidence", [])
        for rows in selected.values() for row in rows
    ), ("Regression needs real crosswalk provenance", collection, source_id)
    records = {cid: {} for cid in CORE_IDS}
    records[collection][number] = core_text(collection, number)
    links, stats = resolve_core_links(selected, records)
    repeated, _ = resolve_repeated_exact_links(selected, records, links)
    links.update(repeated)
    source_rows = {
        row["hadeethenc_id"]: row for rows in selected.values() for row in rows
    }
    global_links, _ = resolve_global_identity_links(source_rows, records, links)
    links.update(global_links)
    return links, stats


def main() -> None:
    candidates, _ = verified_candidates()
    # These official source entries combine an additional version that the target Arabic
    # does not contain. Before the fix, real crosswalk metadata bypassed the coverage gate.
    for collection, number, source_id in (
        ("ahmad", "17020", "66541"),
        ("muslim", "416", "3033"),
        ("bukhari", "5764", "4243"),
    ):
        links, stats = link_one(collection, number, source_id, candidates)
        assert (collection, number) not in links, (
            "Crosswalk must not install a combined source entry as a partial core translation",
            collection, number, source_id,
        )
        assert stats["crosswalk_low_source_coverage_rejected"][collection] == 1

    # A genuine cross-edition Arabic match remains available through the same path.
    links, _ = link_one("bukhari", "9", "10101", candidates)
    assert links[("bukhari", "9")]["hadeethenc_id"] == "10101"
    assert any(row["language"] == "en" for row in links[("bukhari", "9")]["translations"])
    print("HadeethEnc identity checks passed: mixed variants withheld; valid crosswalk retained")


if __name__ == "__main__":
    main()
