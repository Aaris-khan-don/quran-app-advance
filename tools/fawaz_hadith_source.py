"""Read the checked-in Arabic-verified fawaz Hadith translation snapshot.

This module is network-free and is safe for normal deterministic content builds.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "source-vault" / "hadith" / "fawaz-hadith-data" / "current"
COLLECTIONS = ("bukhari", "muslim", "abudawud", "tirmidhi", "nasai", "ibnmajah", "malik")
LANGUAGES = ("en", "ur")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(source: Path = DEFAULT_SOURCE):
    source = source.resolve()
    manifest_path = source / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError("Missing fawaz Hadith snapshot manifest")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if (
        manifest.get("schema") != 1
        or manifest.get("provider") != "fawazahmed0/hadith-api"
        or manifest.get("runtime_network_required") is not False
        or manifest.get("normal_build_network_required") is not False
        or tuple(manifest.get("collections") or ()) != COLLECTIONS
        or tuple(manifest.get("languages") or ()) != LANGUAGES
    ):
        raise ValueError("Unsupported fawaz Hadith snapshot manifest")

    commit = str(manifest.get("provider_commit") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("fawaz Hadith snapshot has no pinned upstream commit")

    redistribution = manifest.get("redistribution_basis") or {}
    if redistribution.get("huggingface_dataset_license") != "cc0-1.0":
        raise ValueError("fawaz Hadith snapshot lost its CC0 dataset license declaration")
    if redistribution.get("github_repository_license") != "Unlicense/public-domain dedication":
        raise ValueError("fawaz Hadith snapshot lost its upstream public-domain license declaration")

    declared = manifest.get("files") or {}
    expected_names = {
        f"translations/{collection}.{language}.jsonl"
        for collection in COLLECTIONS for language in LANGUAGES
    } | {
        "UPSTREAM_LICENSE.txt",
        "UPSTREAM_REFERENCES.md",
        "HUGGINGFACE_DATASET_CARD.md",
    }
    if set(declared) != expected_names:
        raise ValueError("fawaz Hadith snapshot file inventory changed")

    records = {}
    counts = {collection: {language: 0 for language in LANGUAGES} for collection in COLLECTIONS}
    total = 0

    for rel in sorted(expected_names):
        item = declared[rel]
        path = (source / rel).resolve()
        if source not in path.parents or not path.is_file():
            raise ValueError("Missing/unsafe fawaz snapshot file: " + rel)
        expected_hash = str(item.get("sha256") or "")
        if not re.fullmatch(r"[0-9a-f]{64}", expected_hash) or sha256(path) != expected_hash:
            raise ValueError("fawaz snapshot checksum mismatch: " + rel)
        if not rel.endswith(".jsonl"):
            continue

        name = Path(rel).name
        collection, language, _ = name.split(".", 2)
        rows = 0
        for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not raw.strip():
                continue
            row = json.loads(raw)
            number = str(row.get("core_record_number") or "").strip()
            text = str(row.get("text") or "").strip()
            verification = row.get("verification") or {}
            if (
                row.get("collection") != collection
                or row.get("language") != language
                or not re.fullmatch(r"\d+", number)
                or not text
                or row.get("source_commit") != commit
                or hashlib.sha256(text.encode("utf-8")).hexdigest()
                    != verification.get("translation_sha256")
                or not re.fullmatch(
                    r"[0-9a-f]{64}", str(verification.get("core_arabic_sha256") or "")
                )
            ):
                raise ValueError(f"Invalid fawaz snapshot row {rel}:{line_no}")

            key = (collection, number, language)
            if key in records:
                raise ValueError("Duplicate fawaz snapshot mapping: " + repr(key))
            records[key] = row
            rows += 1

        expected_rows = int(item.get("records") or 0)
        if rows != expected_rows:
            raise ValueError(
                f"fawaz snapshot row count mismatch for {rel}: {rows} != {expected_rows}"
            )
        counts[collection][language] = rows
        total += rows

    if total != int(manifest.get("translation_record_count") or 0):
        raise ValueError("fawaz snapshot total translation count mismatch")

    return manifest, records, counts
