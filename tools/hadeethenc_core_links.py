#!/usr/bin/env python3
"""Safely link official HadeethEnc translations onto matching core-nine Hadith records.

This module is a network-free build helper. It never fuzzy-matches translations. A link is
accepted only when HadeethEnc itself gives an explicit numbered reference to a supported
collection and the referenced core record contains the same Arabic word sequence after
layout-only/punctuation/vowel-mark normalization. Ambiguous or mismatching candidates are
withheld.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

from hadeethenc_xlsx import parse_workbook, source_identity

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source-vault" / "hadith" / "hadeethenc" / "current"
TERMS = ROOT / "source-vault" / "hadith" / "hadeethenc" / "TERMS.md"
LANGS = ("ar", "en", "ur", "hi")

REFERENCE_PATTERNS = {
    # HadeethEnc renders compact references as "[صحيح مسلم: 2577]" on some surfaces,
    # while the source workbook/reference list commonly uses "صحيح مسلم (4/ 1994) (2577)".
    # The second pattern deliberately accepts only a final pure-numeric parenthesis before a
    # reference separator/end, so page coordinates such as "(4/ 1994)" cannot become Hadith ids.
    "bukhari": (
        r"صحيح\s+البخاري\s*[-–—:]\s*(\d+)",
        r"صحيح\s+البخاري[^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
    "muslim": (
        r"صحيح\s+مسلم\s*[-–—:]\s*(\d+)",
        r"صحيح\s+مسلم[^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
    "abudawud": (
        r"سنن\s+(?:أبي|ابي)\s+داود\s*[-–—:]\s*(\d+)",
        r"سنن\s+(?:أبي|ابي)\s+داود[^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
    "tirmidhi": (
        r"(?:سنن|جامع)\s+الترمذي\s*[-–—:]\s*(\d+)",
        r"(?:سنن|جامع)\s+الترمذي[^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
    "nasai": (
        r"(?:سنن\s+)?(?:النسائي|النسائى)\s*[-–—:]\s*(\d+)",
        r"(?:سنن\s+)?(?:النسائي|النسائى)[^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
    "ibnmajah": (
        r"سنن\s+ابن\s+ماج[هة]\s*[-–—:]\s*(\d+)",
        r"سنن\s+ابن\s+ماج[هة][^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
    "malik": (
        r"موطأ\s+(?:الإمام\s+)?مالك\s*[-–—:]\s*(\d+)",
        r"موطأ\s+(?:الإمام\s+)?مالك[^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
    "ahmad": (
        r"مسند\s+(?:الإمام\s+)?أحمد\s*[-–—:]\s*(\d+)",
        r"مسند\s+(?:الإمام\s+)?أحمد[^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
    "darimi": (
        r"سنن\s+الدارمي\s*[-–—:]\s*(\d+)",
        r"سنن\s+الدارمي[^،؛,.;\n]{0,120}?\((\d+)\)(?=\s*(?:[،؛,.;]|$))",
    ),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def official_url(value: str) -> bool:
    parsed = urlparse(str(value or ""))
    return parsed.scheme == "https" and parsed.hostname == "hadeethenc.com"


def match_identity(value: str) -> str:
    """Preserve exact letters/digits/order while ignoring marks and layout punctuation."""
    words = []
    current = []
    for ch in unicodedata.normalize("NFC", str(value or "")):
        category = unicodedata.category(ch)
        if category.startswith("M") or ch in {"\u200e", "\u200f", "\u0640"}:
            continue
        if category.startswith("L") or category.startswith("N"):
            current.append(ch)
        elif current:
            words.append("".join(current))
            current = []
    if current:
        words.append("".join(current))
    return " ".join(words)


def exact_word_span(source_arabic: str, core_arabic: str) -> bool:
    left = match_identity(source_arabic)
    right = match_identity(core_arabic)
    if not left or not right:
        return False
    shorter, longer = (left, right) if len(left) <= len(right) else (right, left)
    # Refuse tiny fragments even when the numbered reference happens to agree.
    if len(shorter.replace(" ", "")) < 18:
        return False
    return f" {shorter} " in f" {longer} "


def explicit_core_references(row: dict) -> list[tuple[str, str]]:
    takhrij = str(row.get("takhrij") or "").strip()
    found = []
    for collection_id, patterns in REFERENCE_PATTERNS.items():
        for pattern in patterns:
            for match in re.finditer(pattern, takhrij):
                ref = (collection_id, str(int(match.group(1))))
                if ref not in found:
                    found.append(ref)
    return found


def verified_candidates() -> tuple[dict[tuple[str, str], list[dict]], dict]:
    manifest_path = SOURCE / "manifest.json"
    if not manifest_path.is_file() or not TERMS.is_file():
        raise ValueError("HadeethEnc source snapshot/terms evidence is missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != 1 or manifest.get("provider") != "HadeethEnc.com":
        raise ValueError("Unsupported HadeethEnc source manifest")
    if manifest.get("runtime_network_required") is not False:
        raise ValueError("HadeethEnc core-link source must be offline")

    declared = {}
    for item in manifest.get("languages", []):
        language = str(item.get("language") or "").lower()
        if language in declared:
            raise ValueError(f"Duplicate HadeethEnc language {language}")
        declared[language] = item
    if set(declared) != set(LANGS):
        raise ValueError("HadeethEnc snapshot must contain exactly ar/en/ur/hi")

    parsed = {}
    versions = {}
    for language in LANGS:
        meta = declared[language]
        path = SOURCE / f"{language}.xlsx"
        if not path.is_file():
            raise ValueError(f"Missing HadeethEnc workbook: {language}")
        if path.stat().st_size != int(meta.get("bytes") or 0) or sha256(path) != meta.get("sha256"):
            raise ValueError(f"HadeethEnc {language} source checksum mismatch")
        if not official_url(meta.get("source_url")) or not official_url(meta.get("download_url")):
            raise ValueError(f"HadeethEnc {language} source is not the official HTTPS host")
        workbook = parse_workbook(path, language)
        expected_version = str(meta.get("version") or "").strip()
        if workbook.get("version") and workbook["version"] != expected_version:
            raise ValueError(
                f"HadeethEnc {language} version mismatch: {workbook['version']} != {expected_version}"
            )
        parsed[language] = workbook["records"]
        versions[language] = expected_version

    canonical = parsed["ar"]
    withheld = {}
    for language in ("en", "ur", "hi"):
        translated = parsed[language]
        extra = sorted(set(translated) - set(canonical), key=int)
        if extra:
            raise ValueError(
                f"HadeethEnc {language} contains ids absent from Arabic source: {extra[:10]}"
            )
        withheld[language] = {
            hid for hid, row in translated.items()
            if source_identity(row["arabic"]) != source_identity(canonical[hid]["arabic"])
        }

    candidates: dict[tuple[str, str], list[dict]] = {}
    referenced_rows = 0
    for hid in sorted(canonical, key=int):
        source = canonical[hid]
        refs = explicit_core_references(source)
        if not refs:
            continue
        translations = []
        for language in ("en", "ur", "hi"):
            translated = parsed[language].get(hid)
            if not translated or hid in withheld[language]:
                continue
            text = str(translated.get("translation") or "").strip()
            if not text:
                continue
            link = translated.get("link") or f"https://hadeethenc.com/{language}/browse/hadith/{hid}"
            translations.append({
                "language": language,
                "text": text,
                "revision": "v" + versions[language],
                "status": "released",
                "source_ref": f"HadeethEnc.com · v{versions[language]} · {link}",
            })
        if not translations:
            continue
        referenced_rows += 1
        for key in refs:
            candidates.setdefault(key, []).append({
                "hadeethenc_id": hid,
                "arabic": source["arabic"],
                "translations": translations,
            })

    return candidates, {
        "candidate_reference_keys": len(candidates),
        "candidate_hadeethenc_rows": referenced_rows,
        "versions": versions,
    }


def link_for_core_record(
    candidates: list[dict],
    core_hadith_id: str,
    collection_id: str,
    record_number: str,
    core_arabic: str,
) -> dict:
    matches = [item for item in candidates if exact_word_span(item["arabic"], core_arabic)]
    if len(matches) != 1:
        return {
            "status": "ambiguous" if len(matches) > 1 else "unmatched",
            "editorial_translations": [],
            "references": [],
        }

    match = matches[0]
    hid = match["hadeethenc_id"]
    editorial = []
    for item in match["translations"]:
        language = item["language"]
        editorial.append({
            "id": f"{core_hadith_id}:T:{language}:hadeethenc:{hid}:{item['revision']}",
            "language": language,
            "text": item["text"],
            "revision": item["revision"],
            "status": item["status"],
            "source_ref": (
                item["source_ref"]
                + f" · linked to {collection_id}:{record_number} by explicit HadeethEnc "
                  "numbered reference + strict Arabic word-sequence identity"
            ),
        })
    return {
        "status": "linked",
        "hadeethenc_id": hid,
        "editorial_translations": editorial,
        "references": [{"scheme": "hadeethenc-linked", "value": hid}],
    }
