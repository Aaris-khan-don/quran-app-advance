#!/usr/bin/env python3
"""Freeze exact parallel Arabic narrations with their published CTAN English.

Maintainer-only acquisition. Normal content/Android builds never call this tool.
The source collection and its own record number remain visible: this is not a
claim that CTAN publishes an Ahmad or Darimi English edition.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from ctan_parallel_identity import NORMALIZATION_VERSION, parallel_narration_identity
from hadeethenc_core_links import match_identity

CORE = ROOT / "source-vault/hadith/open-hadith-data"
OUT = ROOT / "source-vault/hadith/ctan-hadith/en-parallel-exact"
TARGETS = ("ahmad", "darimi")
METHOD = "parallel_complete_narration_exact"
PROVIDER = "CTAN parallel narration English"
EXPECTED_CORE_SHA256 = "c679ed4e50f0ac93fee81a17b5580a493cc51c7e3e6a2139d18e294fbe05b2b1"
EXPECTED_ACCEPTED = {"ahmad": 169, "darimi": 12}
# Reviewed against the original bilingual source row: its English omits the
# second Ibn Umar report present in its Arabic, so it cannot cover a whole target.
INCOMPLETE_SOURCE_ROWS = {("muslim", "1759")}


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def text_sha(value: str) -> str:
    return sha(value.encode("utf-8"))


def main() -> None:
    # Deferred so the runtime integrity helper stays independent of acquisition.
    from acquire_ctan_hadith_en import (
        CTAN_EXPECTED_SHA256, CTAN_PACKAGE_PAGE, CTAN_PACKAGE_VERSION,
        TARGETS as SOURCE_COLLECTIONS, fetch_ctan, load_core, parse_def,
    )
    from prepare_open_hadith_data import git_blob_sha1, source_paths

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path,
                        help="Read the pinned archive locally; do not access the network")
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    if args.archive:
        raw = args.archive.read_bytes()
    else:
        raw, _ = fetch_ctan()
    if sha(raw) != CTAN_EXPECTED_SHA256:
        raise ValueError("CTAN archive checksum does not match the pinned source")

    archive = zipfile.ZipFile(io.BytesIO(raw))
    readme = archive.read("hadith/README.md")
    readme_text = readme.decode("utf-8")
    for required in (f"Version {CTAN_PACKAGE_VERSION}", "English translations",
                     "Hadith text data", "Public domain", "source: The Unlicense"):
        if required not in readme_text:
            raise ValueError(f"CTAN version/license evidence missing: {required}")

    source_by_narration = defaultdict(list)
    source_counts = Counter()
    for name in sorted(archive.namelist()):
        match = re.fullmatch(r"hadith/tex/([^/]+)/hadithtext-\1-ch\d+\.def", name)
        if not match:
            continue
        collection = match[1]
        if collection not in SOURCE_COLLECTIONS:
            raise ValueError(f"Unexpected CTAN collection: {collection}")
        source_bytes = archive.read(name)
        for row in parse_def(source_bytes.decode("utf-8"), collection, name):
            source_counts[collection] += 1
            if (collection, row["source_number"]) in INCOMPLETE_SOURCE_ROWS:
                continue
            identity = parallel_narration_identity(row["arabic"])
            if identity:
                source_by_narration[identity].append({
                    **row, "collection": collection,
                    "source_file_sha256": sha(source_bytes),
                })
    if set(source_counts) != set(SOURCE_COLLECTIONS):
        raise ValueError("CTAN archive does not contain the seven expected collections")

    inventory_bytes = (CORE / "SOURCE.json").read_bytes()
    if sha(inventory_bytes) != EXPECTED_CORE_SHA256:
        raise ValueError("CTAN parallel acquisition requires the pinned Arabic core inventory")
    inventory = json.loads(inventory_bytes)
    stats = {collection: Counter() for collection in TARGETS}
    accepted = []
    core_files = []
    for collection in TARGETS:
        paths = source_paths(CORE, inventory["collections"][collection]["local"])
        if git_blob_sha1(paths) != inventory["collections"][collection]["git_blob_sha1"]:
            raise ValueError(f"Pinned Arabic source changed: {collection}")
        core = load_core(collection)
        for path in paths:
            core_files.append({"path": path.relative_to(CORE).as_posix(),
                               "sha256": sha(path.read_bytes())})
        for number, arabic in sorted(core.items(), key=lambda item: int(item[0])):
            stats[collection]["core_rows_considered"] += 1
            identity = parallel_narration_identity(arabic)
            if not identity:
                stats[collection]["no_complete_named_narration"] += 1
                continue
            candidates = source_by_narration.get(identity, [])
            if not candidates:
                stats[collection]["no_exact_source_narration"] += 1
                continue
            if len({row["text"] for row in candidates}) != 1:
                stats[collection]["distinct_english_collision_quarantined"] += 1
                continue
            row = min(candidates, key=lambda item: (item["collection"], item["source_number"]))
            accepted.append({
                "collection": collection,
                "core_record_number": number,
                "language": "en",
                "text": row["text"],
                "translation_kind": "parallel_narration_english",
                "display_note": (
                    f"English of the same Arabic narration in {row['collection']} "
                    f"{row['source_number']}; outer chain differs; not an "
                    f"{collection}-edition translation."
                ),
                "source": PROVIDER,
                "source_collection": row["collection"],
                "source_record_number": row["source_number"],
                "source_file": row["source_file"],
                "source_file_sha256": row["source_file_sha256"],
                "source_package_version": CTAN_PACKAGE_VERSION,
                "source_package_page": CTAN_PACKAGE_PAGE,
                "source_archive_sha256": CTAN_EXPECTED_SHA256,
                "source_arabic": row["arabic"],
                "target_arabic": arabic,
                "shared_arabic": identity,
                "verification": {
                    "match_method": METHOD,
                    "normalization_version": NORMALIZATION_VERSION,
                    "source_arabic_sha256": text_sha(match_identity(row["arabic"])),
                    "core_arabic_sha256": text_sha(match_identity(arabic)),
                    "shared_arabic_sha256": text_sha(identity),
                    "translation_sha256": text_sha(row["text"]),
                },
            })
            stats[collection]["accepted_rows"] += 1

    actual_counts = {cid: stats[cid]["accepted_rows"] for cid in TARGETS}
    if actual_counts != EXPECTED_ACCEPTED:
        raise ValueError(f"Pinned exact parallel coverage changed: {actual_counts}")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    translations = out / "translations.jsonl"
    translations.write_text("".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in accepted
    ), encoding="utf-8")
    (out / "SOURCE_README.md").write_bytes(readme)
    policy = (
        "Read Arabic and unchanged published English from the same pinned CTAN .def row. "
        "Choose a named narrator anchor before the FIRST Prophet mention and recognized "
        "narrative opening action; compare the entire "
        "remaining normalized Arabic sequence including that narrator, introduction, and ending. "
        "Only exact equality is accepted. Reject unnamed narrator anchors, short reports, "
        "partial spans, split/merge, approximate/semantic joins and distinct-English collisions. "
        "Known honorifics, marks and punctuation are normalized; original source and target "
        "Arabic are retained. Preserve the source collection/number and explicitly label "
        "parallel-narration English. No source grades are transferred to the target chain."
    )
    (out / "README.md").write_text(
        "# CTAN English for exact parallel Arabic narrations\n\n"
        "This is published English from seven CTAN collections, linked to matching complete "
        "narration wording in Ahmad or Darimi. It is not a translation of the target edition's "
        "outer chain and is always labelled with the original collection and record number. "
        "It is a lower-priority fallback only; existing direct translations remain preferred.\n\n"
        + policy + "\n\n"
        "The former last-Prophetic-marker candidates (Ahmad 479 / Darimi 44) are not used. "
        "That rule could omit a story's opening or attach a different narrator's English. "
        "The new snapshot compares original bilingual source rows and their named narrator.\n\n"
        "All twelve accepted Darimi source/target pairs were inspected for matching narrator, "
        "opening context and complete matn; the English remains verbatim from the package. "
        "This is a text-alignment check, not a scholarly authenticity judgment.\n\n"
        "Rebuild this snapshot with `python tools/acquire_ctan_parallel_exact.py --archive "
        "/path/to/hadith-1.1.0.zip`. Acquisition alone may fetch the archive if omitted. "
        "Normal content and Android builds use only these checked-in files.\n",
        encoding="utf-8",
    )
    license_text = (
        "# CTAN source license evidence\n\n"
        f"Source: {CTAN_PACKAGE_PAGE}\n\nVersion: {CTAN_PACKAGE_VERSION}\n\n"
        f"Pinned archive SHA-256: {CTAN_EXPECTED_SHA256}\n\n"
        "The unmodified archive README is frozen as SOURCE_README.md. Its License section "
        "distinguishes LPPL 1.3c package code/documentation from the generated Hadith text "
        "data (.def files), which it declares Public domain (source: The Unlicense). "
        "Only those data rows are reused. The declaration and upstream source remain "
        "attributed here; free access by itself is not the redistribution basis.\n"
    )
    (out / "LICENSE-EVIDENCE.md").write_text(license_text, encoding="utf-8")
    manifest = {
        "schema": 1,
        "provider": PROVIDER,
        "package_version": CTAN_PACKAGE_VERSION,
        "captured_on": "2026-09-27",
        "runtime_network_required": False,
        "normal_build_network_required": False,
        "source_page": CTAN_PACKAGE_PAGE,
        "source_archive_sha256": CTAN_EXPECTED_SHA256,
        "source_readme_sha256": sha(readme),
        "license_evidence_sha256": text_sha(license_text),
        "license_declaration": "Hadith text data (.def files): Public domain (source: The Unlicense)",
        "core_source_sha256": sha(inventory_bytes),
        "core_upstream_commit": inventory["upstream_commit"],
        "core_files": core_files,
        "collections": {cid: stats[cid]["accepted_rows"] for cid in TARGETS},
        "translation_record_count": len(accepted),
        "translations_sha256": sha(translations.read_bytes()),
        "translation_kind": "parallel_narration_english",
        "normalization_version": NORMALIZATION_VERSION,
        "verification_policy": policy,
        "source_collection_counts": dict(sorted(source_counts.items())),
        "incomplete_source_rows_rejected": [
            {"source_collection": collection, "source_record_number": number,
             "reason": "Published English omits the second report present in its Arabic."}
            for collection, number in sorted(INCOMPLETE_SOURCE_ROWS)
        ],
        "stats": {cid: dict(sorted(stats[cid].items())) for cid in TARGETS},
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps({"collections": manifest["collections"],
                      "translations_sha256": manifest["translations_sha256"],
                      "translation_record_count": len(accepted)}, indent=2))


if __name__ == "__main__":
    main()
