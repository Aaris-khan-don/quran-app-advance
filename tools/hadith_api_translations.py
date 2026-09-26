#!/usr/bin/env python3
"""Pinned Bukhari/Muslim translation witnesses from fawazahmed0/hadith-api.

The translated edition's own Arabic twin is the identity witness. A translation is attachable to
Aaris core-nine only when the normalized Arabic wording is unique in BOTH the translated source
collection and the pinned Open-Hadith-Data collection. Record numbers alone are never trusted.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source-vault" / "hadith" / "hadith-api-v1"
ROW = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*\|\s*(.+?)\s*$")
FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ؤ": "و", "ئ": "ي", "ى": "ي",
})


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data: bytes) -> str:
    h = hashlib.sha1()
    h.update(f"blob {len(data)}\0".encode("ascii"))
    h.update(data)
    return h.hexdigest()


def arabic_identity(value: str) -> str:
    """Comparison-only identity. It never mutates displayed source text."""
    value = unicodedata.normalize("NFC", value or "").translate(FOLD)
    out = []
    spaced = False
    for ch in value:
        category = unicodedata.category(ch)
        if category.startswith("M") or ch == "\u0640":
            continue
        if category.startswith("L") or category.startswith("N"):
            out.append(ch)
            spaced = False
        elif not spaced:
            out.append(" ")
            spaced = True
    return " ".join("".join(out).split())


def _read_checked(name: str, meta: dict) -> str:
    path = SOURCE / name
    if not path.is_file():
        raise ValueError(f"Missing pinned translated Hadith source: {path}")
    compressed = path.read_bytes()
    if sha256_bytes(compressed) != meta["gzip_sha256"]:
        raise ValueError(f"Compressed source checksum mismatch: {name}")
    raw = gzip.decompress(compressed)
    if len(raw) != int(meta["raw_bytes"]):
        raise ValueError(f"Raw source size mismatch: {name}")
    if sha256_bytes(raw) != meta["raw_sha256"]:
        raise ValueError(f"Raw source SHA-256 mismatch: {name}")
    if git_blob_sha1(raw) != meta["git_blob_sha1"]:
        raise ValueError(f"Raw source Git blob mismatch: {name}")
    return raw.decode("utf-8-sig")


def _records(text: str, source_name: str) -> dict[str, str]:
    records = {}
    for line_no, line in enumerate(text.splitlines(), 1):
        match = ROW.match(line)
        if not match:
            continue
        number, body = match.groups()
        body = " ".join(body.split())
        if not body:
            raise ValueError(f"{source_name}:{line_no}: empty source record")
        if number in records:
            raise ValueError(f"{source_name}:{line_no}: duplicate source record {number}")
        records[number] = body
    if not records:
        raise ValueError(f"No Hadith rows parsed from {source_name}")
    return records


class TranslationWitnesses:
    def __init__(self):
        manifest_path = SOURCE / "SOURCE.json"
        license_path = SOURCE / "LICENSE"
        if not manifest_path.is_file() or not license_path.is_file():
            raise ValueError("Pinned hadith-api translation snapshot is incomplete")
        self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if self.manifest.get("schema") != 1:
            raise ValueError("Unsupported hadith-api source manifest")
        if git_blob_sha1(license_path.read_bytes()) != self.manifest["license_blob_sha1"]:
            raise ValueError("Pinned hadith-api LICENSE differs from source manifest")

        files = self.manifest.get("files") or {}
        self.editions = self.manifest.get("editions") or {}
        self.arabic = {}
        self.translated = {}
        self.orphan_translation_numbers = {}
        self.identity_index = {}
        self.source_identity_counts = {}
        self.stats = {
            "mapped_records": Counter(),
            "translations": Counter(),
            "withheld": Counter(),
        }

        for collection in ("bukhari", "muslim"):
            arabic_name = f"ara-{collection}.txt.gz"
            arabic_rows = _records(_read_checked(arabic_name, files[arabic_name]), arabic_name)
            self.arabic[collection] = arabic_rows

            identities = defaultdict(list)
            for number, text in arabic_rows.items():
                key = arabic_identity(text)
                if key:
                    identities[key].append(number)
            self.identity_index[collection] = identities
            self.source_identity_counts[collection] = Counter(
                arabic_identity(text) for text in arabic_rows.values() if arabic_identity(text)
            )

            for language, prefix in (("en", "eng"), ("ur", "urd")):
                name = f"{prefix}-{collection}.txt.gz"
                rows = _records(_read_checked(name, files[name]), name)
                orphan = sorted(set(rows) - set(arabic_rows))
                self.orphan_translation_numbers[f"{collection}:{language}"] = orphan
                # A translation without its same-edition Arabic witness cannot pass the
                # identity gate, so quarantine it instead of rejecting the whole snapshot.
                self.translated[(collection, language)] = {
                    number: text for number, text in rows.items() if number in arabic_rows
                }

    @property
    def collections(self):
        return ("bukhari", "muslim")

    @property
    def license_path(self):
        return SOURCE / "LICENSE"

    @property
    def manifest_path(self):
        return SOURCE / "SOURCE.json"

    def translations_for(self, collection: str, hadith_id: str, arabic: str,
                         core_identity_counts: Counter) -> tuple[list[dict], list[dict]]:
        key = arabic_identity(arabic)
        if not key:
            self.stats["withheld"]["empty_identity"] += 1
            return [], []
        if core_identity_counts[key] != 1:
            self.stats["withheld"]["core_non_unique"] += 1
            return [], []
        source_numbers = self.identity_index[collection].get(key, [])
        if len(source_numbers) != 1:
            self.stats["withheld"]["source_unmatched" if not source_numbers else "source_non_unique"] += 1
            return [], []

        source_number = source_numbers[0]
        editorial = []
        for language, prefix in (("en", "eng"), ("ur", "urd")):
            text = self.translated[(collection, language)].get(source_number)
            if not text:
                continue
            edition = self.editions[f"{prefix}-{collection}"]
            translator = edition["translator"]
            revision = "hadith-api-" + self.manifest["upstream_commit"][:12]
            editorial.append({
                "id": f"{hadith_id}:T:{language}:{revision}:{source_number}",
                "language": language,
                "text": text,
                "revision": revision,
                "status": "released",
                "source_ref": (
                    f"fawazahmed0/hadith-api@{self.manifest['upstream_commit'][:12]} · "
                    f"{prefix}-{collection} · source {source_number} · {translator}"
                ),
            })
            self.stats["translations"][f"{collection}:{language}"] += 1

        if not editorial:
            self.stats["withheld"]["no_translation"] += 1
            return [], []

        self.stats["mapped_records"][collection] += 1
        refs = [{
            "scheme": "hadith-api-v1",
            "value": f"{collection}:{source_number}",
        }]
        return editorial, refs

    def summary(self) -> dict:
        source_counts = {c: len(self.arabic[c]) for c in self.collections}
        translation_counts = {
            f"{c}:{lang}": len(self.translated[(c, lang)])
            for c in self.collections for lang in ("en", "ur")
        }
        return {
            "provider": self.manifest["provider"],
            "upstream_commit": self.manifest["upstream_commit"],
            "source_record_counts": source_counts,
            "source_translation_counts": translation_counts,
            "orphan_translation_numbers": self.orphan_translation_numbers,
            "mapped_core_records": dict(self.stats["mapped_records"]),
            "installed_translation_counts": dict(self.stats["translations"]),
            "withheld_counts": dict(self.stats["withheld"]),
            "editions": self.editions,
            "identity_policy": self.manifest["identity_policy"],
            "license": self.manifest["license"],
        }
