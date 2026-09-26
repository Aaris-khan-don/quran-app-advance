#!/usr/bin/env python3
"""Prepare pinned, aligned English Sahih editions as separate Aaris evidence collections.

These editions deliberately remain separate from the Open-Hadith-Data core-nine spine because
their numbering/counts differ. Arabic and English are joined only inside the same upstream edition
by exact record id.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source-vault" / "hadith" / "fawaz-translated-sahihs"
ROW = re.compile(r"^([0-9]+(?:\.[0-9]+)?)\s*\|\s*(.*)$")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(path: Path) -> str:
    size = path.stat().st_size
    h = hashlib.sha1()
    h.update(f"blob {size}\0".encode("ascii"))
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def rows(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with path.open("r", encoding="utf-8-sig") as f:
        for line_no, line in enumerate(f, 1):
            match = ROW.match(line.rstrip("\r\n"))
            if not match:
                continue
            number, text = match.group(1), match.group(2).strip()
            if not text or number in out:
                raise ValueError(f"{path.name}:{line_no}: duplicate/empty record {number!r}")
            out[number] = text
    return out


def trailing_metadata(path: Path) -> dict:
    text = path.read_text(encoding="utf-8-sig")
    start = text.rfind("\n{")
    if start < 0:
        raise ValueError(f"{path.name}: trailing source metadata missing")
    return json.loads(text[start + 1 :])


def prepare(output: Path) -> dict:
    source_manifest = SOURCE / "SOURCE.json"
    license_path = SOURCE / "LICENSE"
    if not source_manifest.is_file() or not license_path.is_file():
        raise ValueError("Pinned translated Sahih source snapshot is missing")

    source = json.loads(source_manifest.read_text(encoding="utf-8"))
    if source.get("schema") != 1:
        raise ValueError("Unsupported translated Sahih source schema")
    upstream_commit = str(source.get("upstream_commit") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", upstream_commit):
        raise ValueError("Translated Sahih source has no pinned upstream commit")
    if git_blob_sha1(license_path) != source.get("license_git_blob_sha1"):
        raise ValueError("Translated Sahih source license blob changed")
    if sha256(license_path) != source.get("license_sha256"):
        raise ValueError("Translated Sahih source license checksum changed")

    records_dir = output / "records"
    licenses_dir = output / "LICENSES"
    records_dir.mkdir(parents=True, exist_ok=True)
    licenses_dir.mkdir(parents=True, exist_ok=True)
    out_path = records_dir / "translated-sahih-english.jsonl"
    copied_license = licenses_dir / "FAWAZ_HADITH_API_UNLICENSE.txt"
    shutil.copyfile(license_path, copied_license)

    counts = {}
    translators = {}
    source_inventory = {}

    with out_path.open("w", encoding="utf-8", newline="\n") as out:
        for base_name in ("bukhari", "muslim"):
            spec = source["collections"][base_name]
            ar_path = SOURCE / spec["arabic"]
            en_path = SOURCE / spec["translation"]
            for path, expected_blob, expected_sha in (
                (ar_path, spec["arabic_git_blob_sha1"], spec["arabic_sha256"]),
                (en_path, spec["translation_git_blob_sha1"], spec["translation_sha256"]),
            ):
                if not path.is_file():
                    raise ValueError(f"Missing translated Sahih source: {path.name}")
                if git_blob_sha1(path) != expected_blob or sha256(path) != expected_sha:
                    raise ValueError(f"Translated Sahih source changed: {path.name}")

            arabic = rows(ar_path)
            english = rows(en_path)
            if set(arabic) != set(english):
                raise ValueError(f"{base_name}: Arabic/English record-id parity failed")
            expected = int(spec["records"])
            if len(arabic) != expected:
                raise ValueError(f"{base_name}: expected {expected} aligned rows, found {len(arabic)}")

            metadata = trailing_metadata(en_path)
            translator = str(spec["translator"])
            if (metadata.get("book") != base_name or metadata.get("language") != "English"
                    or metadata.get("author") != translator):
                raise ValueError(f"{base_name}: translator/source metadata drift")

            collection_id = str(spec["collection_id"])
            edition = f"fawaz-hadith-api-{upstream_commit[:12]}"
            out.write(compact({
                "type": "collection",
                "id": collection_id,
                "group": "translated_editions",
                "name_en": str(spec["name_en"]),
                "name_ar": "صحيح البخاري" if base_name == "bukhari" else "صحيح مسلم",
                "kind": "translated_sahih_edition",
                "edition": edition,
            }) + "\n")

            for number, arabic_text in arabic.items():
                hid = f"H:{collection_id}:{edition}:0:{number}"
                out.write(compact({
                    "type": "hadith",
                    "id": hid,
                    "collection_id": collection_id,
                    "book_id": None,
                    "chapter_id": None,
                    "record_number": number,
                    "record_kind": "translated_hadith",
                    "arabic": arabic_text,
                    "english": english[number],
                    "source_ref": (
                        f"fawazahmed0/hadith-api@{upstream_commit[:12]} · "
                        f"{base_name}:{number} · English translation: {translator}"
                    ),
                    "references": [
                        {"scheme": "fawaz-hadith-api", "value": f"{base_name}:{number}"},
                        {"scheme": "translator", "value": translator},
                    ],
                }) + "\n")

            counts[collection_id] = expected
            translators[collection_id] = translator
            source_inventory[collection_id] = {
                "base_collection": base_name,
                "translator": translator,
                "records": expected,
                "upstream_repository": source["upstream_repository"],
                "upstream_commit": upstream_commit,
                "arabic_git_blob_sha1": spec["arabic_git_blob_sha1"],
                "translation_git_blob_sha1": spec["translation_git_blob_sha1"],
                "identity_gate": spec["identity_gate"],
                "rights_note": (
                    "The source repository carries an Unlicense file. Translation authorship "
                    "is preserved from the edition metadata; underlying translation copyright "
                    "was not independently adjudicated by Aaris."
                ),
            }

    return {
        "collection_ids": list(counts),
        "record_counts": counts,
        "translators": translators,
        "upstream_commit": upstream_commit,
        "files": {
            "records/translated-sahih-english.jsonl": sha256(out_path),
            "LICENSES/FAWAZ_HADITH_API_UNLICENSE.txt": sha256(copied_license),
        },
        "license_file": "LICENSES/FAWAZ_HADITH_API_UNLICENSE.txt",
        "source_inventory": source_inventory,
    }
