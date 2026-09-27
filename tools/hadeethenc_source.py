#!/usr/bin/env python3
"""Convert the pinned official HadeethEnc Arabic snapshot to Aaris Hadith JSONL.

This build step is network-free and intentionally Arabic-only. Translation workbooks, translated
search context, and translation fallback layers are not part of the canonical Hadith pack.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

from hadeethenc_xlsx import parse_workbook

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source-vault" / "hadith" / "hadeethenc" / "current"
TERMS = ROOT / "source-vault" / "hadith" / "hadeethenc" / "TERMS.md"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def official_url(value: str) -> bool:
    parsed = urlparse(str(value or ""))
    return parsed.scheme == "https" and parsed.hostname == "hadeethenc.com"


def prepare(output: Path) -> dict:
    manifest_path = SOURCE / "manifest.json"
    workbook_path = SOURCE / "ar.xlsx"
    if not manifest_path.is_file() or not workbook_path.is_file() or not TERMS.is_file():
        raise ValueError("HadeethEnc Arabic source snapshot/terms evidence is missing")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != 1 or manifest.get("provider") != "HadeethEnc.com":
        raise ValueError("Unsupported HadeethEnc source manifest")
    if manifest.get("runtime_network_required") is not False:
        raise ValueError("HadeethEnc build source must be offline")

    languages = manifest.get("languages") or []
    if len(languages) != 1 or languages[0].get("language") != "ar":
        raise ValueError("HadeethEnc snapshot must be Arabic-only")
    meta = languages[0]
    if workbook_path.stat().st_size != int(meta.get("bytes") or 0) or sha256(workbook_path) != meta.get("sha256"):
        raise ValueError("HadeethEnc Arabic source checksum mismatch")
    if not official_url(meta.get("source_url")) or not official_url(meta.get("download_url")):
        raise ValueError("HadeethEnc Arabic source is not the official HTTPS host")

    workbook = parse_workbook(workbook_path, "ar")
    version = str(meta.get("version") or "").strip()
    if workbook.get("version") and workbook["version"] != version:
        raise ValueError(f"HadeethEnc Arabic version mismatch: {workbook['version']} != {version}")
    canonical = workbook["records"]

    records_dir = output / "records"
    licenses_dir = output / "LICENSES"
    meta_dir = output / "META"
    records_dir.mkdir(parents=True, exist_ok=True)
    licenses_dir.mkdir(parents=True, exist_ok=True)
    meta_dir.mkdir(parents=True, exist_ok=True)
    record_path = records_dir / "hadeethenc.jsonl"
    terms_out = licenses_dir / "HADEETHENC_TERMS.md"
    meta_out = meta_dir / "HADEETHENC_SOURCE.json"
    shutil.copyfile(TERMS, terms_out)
    shutil.copyfile(manifest_path, meta_out)

    vowel_marked = 0
    with record_path.open("w", encoding="utf-8", newline="\n") as out:
        out.write(compact({
            "type": "collection",
            "id": "hadeethenc",
            "group": "arabic_evidence",
            "name_en": "HadeethEnc — Arabic Hadiths",
            "name_ar": "موسوعة الأحاديث النبوية",
            "kind": "hadith",
            "edition": "HadeethEnc Arabic v" + version,
        }) + "\n")

        for hid in sorted(canonical, key=int):
            source = canonical[hid]
            arabic = str(source.get("arabic") or "").strip()
            if not arabic:
                raise ValueError(f"HadeethEnc Arabic record {hid} is empty")
            if any(unicodedata.category(ch).startswith("M") for ch in arabic):
                vowel_marked += 1

            grade = str(source.get("grade") or "").strip()
            grades = []
            if grade:
                grade_key = hashlib.sha256(
                    f"hadeethenc|{hid}|{version}|{grade}".encode("utf-8")
                ).hexdigest()[:24]
                grades.append({
                    "id": f"G:hadeethenc:{grade_key}",
                    "grade": grade,
                    "grader": "HadeethEnc.com",
                    "source_version": "ar-v" + version,
                })

            source_link = source.get("link") or f"https://hadeethenc.com/ar/browse/hadith/{hid}"
            out.write(compact({
                "type": "hadith",
                "id": f"H:hadeethenc:official:{hid}",
                "collection_id": "hadeethenc",
                "book_id": None,
                "chapter_id": None,
                "record_number": hid,
                "record_kind": "hadith",
                "arabic": arabic,
                "source_ref": f"HadeethEnc.com · Arabic v{version} · {source_link}",
                "references": [{"scheme": "hadeethenc", "value": hid}],
                "grades": grades,
            }) + "\n")

    return {
        "collection_id": "hadeethenc",
        "records": len(canonical),
        "version": version,
        "vowel_marked_records": vowel_marked,
        "files": {
            "records/hadeethenc.jsonl": sha256(record_path),
            "LICENSES/HADEETHENC_TERMS.md": sha256(terms_out),
            "META/HADEETHENC_SOURCE.json": sha256(meta_out),
        },
        "license_file": "LICENSES/HADEETHENC_TERMS.md",
        "source_manifest": manifest,
    }
