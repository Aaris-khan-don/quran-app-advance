#!/usr/bin/env python3
"""Offline adapter for pinned fawazahmed0/hadith-api Bukhari/Muslim translations.

The source numbering is not the Aaris/Open-Hadith numbering. Joining is therefore performed only
through a unique Arabic narration identity. Number-only and fuzzy joins are forbidden.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source-vault" / "hadith" / "fawaz" / "current"
EXPECTED_PROVIDER = "fawazahmed0/hadith-api"
LINE_RE = re.compile(r"^([0-9]+(?:\.[0-9]+)?)\s*\|\s?(.*)$")
ARABIC_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي",
})


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def arabic_identity(value: str) -> str:
    """Strict-enough cross-edition identity; never used as display text."""
    value = unicodedata.normalize("NFC", value or "").translate(ARABIC_FOLD)
    out = []
    for ch in value:
        cat = unicodedata.category(ch)
        if cat.startswith("M") or cat.startswith("P") or cat.startswith("Z"):
            continue
        if ch in {"ـ", "\u200e", "\u200f", "\ufeff"}:
            continue
        out.append(ch)
    return "".join(out)


def split_payload(text: str):
    marker = text.rfind("\n{")
    if marker < 0:
        raise ValueError("Hadith source metadata JSON tail is missing")
    body = text[:marker].rstrip("\r\n")
    metadata = json.loads(text[marker + 1:])
    return body, metadata


def read_records(path: Path):
    text = gzip.decompress(path.read_bytes()).decode("utf-8-sig")
    body, metadata = split_payload(text)
    records = {}
    for line_no, line in enumerate(body.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        match = LINE_RE.match(line)
        if not match:
            raise ValueError(f"{path.name}:{line_no}: malformed source line")
        number, value = match.group(1), match.group(2).strip()
        if number in records:
            raise ValueError(f"{path.name}: duplicate source record {number}")
        if not value:
            raise ValueError(f"{path.name}:{number}: empty source text")
        records[number] = value
    if not records:
        raise ValueError(f"{path.name}: no records")
    return records, metadata


class FawazTranslations:
    def __init__(self, revision: str, source_manifest: dict, rows: dict, duplicates: dict, files: dict):
        self.revision = revision
        self.source_manifest = source_manifest
        self.rows = rows
        self.duplicates = duplicates
        self.files = files
        self.matched_core = Counter()
        self.translation_counts = Counter()
        self.matched_source_numbers = defaultdict(set)

    def match(self, collection: str, arabic: str, hadith_id: str):
        identity = arabic_identity(arabic)
        source = self.rows.get(collection, {}).get(identity)
        if not source:
            return []
        self.matched_core[collection] += 1
        self.matched_source_numbers[collection].add(source["source_number"])
        out = []
        for language, item in source["translations"].items():
            translator = item.get("translator")
            label = translator or "translator not established in upstream metadata"
            source_ref = (
                f"fawazahmed0/hadith-api@{self.revision[:12]} · {item['edition']} · "
                f"source hadith {source['source_number']} · {label}"
            )
            out.append({
                "id": f"{hadith_id}:T:{language}:fawaz-{self.revision[:12]}",
                "language": language,
                "text": item["text"],
                "revision": "fawaz-" + self.revision[:12],
                "status": "released",
                "source_ref": source_ref,
            })
            self.translation_counts[(collection, language)] += 1
        return out

    def stats(self):
        source_unique = {
            collection: len(rows)
            for collection, rows in self.rows.items()
        }
        return {
            "upstream_commit": self.revision,
            "source_unique_arabic_identities": source_unique,
            "ambiguous_arabic_identities": dict(self.duplicates),
            "matched_core_records": dict(self.matched_core),
            "translation_counts": {
                f"{collection}:{language}": count
                for (collection, language), count in sorted(self.translation_counts.items())
            },
            "matched_source_records": {
                collection: len(numbers)
                for collection, numbers in self.matched_source_numbers.items()
            },
            "join_policy": "UNIQUE_ARABIC_IDENTITY_ONLY; NEVER NUMBER_ONLY; NEVER_FUZZY",
        }


def prepare(output: Path):
    manifest_path = SOURCE / "manifest.json"
    if not manifest_path.is_file():
        return None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != 1 or manifest.get("provider") != EXPECTED_PROVIDER:
        raise ValueError("Unsupported Fawaz Hadith source manifest")
    revision = str(manifest.get("upstream_commit") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Fawaz source has no pinned upstream commit")
    if manifest.get("runtime_network_required") is not False:
        raise ValueError("Fawaz source snapshot must be offline")

    for relative, expected in manifest.get("files", {}).items():
        path = SOURCE / relative
        if not path.is_file() or sha256(path) != expected:
            raise ValueError(f"Fawaz source missing/changed: {relative}")

    config = {
        "bukhari": {
            "arabic": "arabic/bukhari.txt.gz",
            "translations": {
                "en": "translations/bukhari-en.txt.gz",
                "ur": "translations/bukhari-ur.txt.gz",
            },
        },
        "muslim": {
            "arabic": "arabic/muslim.txt.gz",
            "translations": {
                "en": "translations/muslim-en.txt.gz",
                "ur": "translations/muslim-ur.txt.gz",
            },
        },
    }

    rows = {}
    duplicates = {}
    for collection, spec in config.items():
        arabic, arabic_meta = read_records(SOURCE / spec["arabic"])
        if str(arabic_meta.get("book") or "").lower() != collection:
            raise ValueError(f"{collection}: Arabic edition book metadata mismatch")

        translated = {}
        for language, relative in spec["translations"].items():
            records, metadata = read_records(SOURCE / relative)
            if str(metadata.get("book") or "").lower() != collection:
                raise ValueError(f"{collection}/{language}: book metadata mismatch")
            upstream_language = str(metadata.get("language") or "").lower()
            if upstream_language not in {language, "english" if language == "en" else "urdu"}:
                raise ValueError(f"{collection}/{language}: language metadata mismatch")
            expected_author = None
            if collection == "bukhari" and language == "en":
                expected_author = "Muhsin Khan"
            elif collection == "muslim" and language == "en":
                expected_author = "Abdul Hamid Siddiqui"
            if expected_author and str(metadata.get("author") or "").strip() != expected_author:
                raise ValueError(f"{collection}/{language}: translator metadata drift")
            translated[language] = (records, metadata)

        buckets = defaultdict(list)
        for source_number, arabic_text in arabic.items():
            identity = arabic_identity(arabic_text)
            if identity:
                buckets[identity].append(source_number)

        duplicates[collection] = sum(1 for values in buckets.values() if len(values) != 1)
        unique = {}
        source_specs = manifest.get("sources", {})
        for identity, numbers in buckets.items():
            if len(numbers) != 1:
                continue
            number = numbers[0]
            translations = {}
            for language, (records, metadata) in translated.items():
                text = records.get(number)
                if not text:
                    continue
                relative = spec["translations"][language]
                source_spec = source_specs.get(relative, {})
                translator = source_spec.get("translator")
                translations[language] = {
                    "text": text,
                    "edition": source_spec.get("edition") or metadata.get("name") or f"{language}-{collection}",
                    "translator": translator,
                }
            if translations:
                unique[identity] = {
                    "source_number": number,
                    "translations": translations,
                }
        rows[collection] = unique

    licenses = output / "LICENSES"
    meta_dir = output / "META"
    licenses.mkdir(exist_ok=True)
    meta_dir.mkdir(exist_ok=True)
    license_target = licenses / "FAWAZ_UPSTREAM_UNLICENSE.txt"
    references_target = meta_dir / "FAWAZ_UPSTREAM_REFERENCES.md"
    source_target = meta_dir / "FAWAZ_SOURCE.json"
    shutil.copyfile(SOURCE / "LICENSES/UPSTREAM_UNLICENSE.txt", license_target)
    shutil.copyfile(SOURCE / "META/UPSTREAM_REFERENCES.md", references_target)
    source_target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    generated_files = {
        "LICENSES/FAWAZ_UPSTREAM_UNLICENSE.txt": sha256(license_target),
        "META/FAWAZ_UPSTREAM_REFERENCES.md": sha256(references_target),
        "META/FAWAZ_SOURCE.json": sha256(source_target),
    }
    return FawazTranslations(revision, manifest, rows, duplicates, generated_files)
