#!/usr/bin/env python3
"""Safely link official HadeethEnc translations onto matching core-nine Hadith records.

This module is a network-free build helper. Translation and Arabic wording always come from the
checked-in, SHA-256 locked official HadeethEnc XLSX snapshots. A small checked-in reference-only
crosswalk supplies collection/number metadata that the XLSX export omits. The crosswalk contains no
Hadith or translation text.

A core link is accepted only when:
1. the crosswalk names an explicit supported collection + record number for that HadeethEnc id;
2. that id exists in the current official Arabic workbook;
3. the referenced core record contains the same Arabic word sequence after layout-only,
   punctuation and vowel-mark normalization; and
4. exactly one candidate matches.

There is no fuzzy, semantic or guessed cross-edition mapping.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlparse

from hadeethenc_xlsx import parse_workbook, source_identity

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source-vault" / "hadith" / "hadeethenc" / "current"
TERMS = ROOT / "source-vault" / "hadith" / "hadeethenc" / "TERMS.md"
CROSSWALK = ROOT / "source-vault" / "hadith" / "hadeethenc" / "reference-crosswalk.json"
LANGS = ("ar", "en", "ur", "hi")
CORE_IDS = (
    "bukhari", "muslim", "nasai", "abudawud", "tirmidhi",
    "ibnmajah", "malik", "ahmad", "darimi",
)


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
    """Comparison form for cross-edition Arabic: marks/punctuation removed, letters normalized."""
    out = []
    for ch in unicodedata.normalize("NFD", str(value or "")):
        category = unicodedata.category(ch)
        if category.startswith("M") or ch in {"\u200e", "\u200f", "\u0640"}:
            continue
        if ch in "إأآٱ":
            ch = "ا"
        elif ch == "ى":
            ch = "ي"
        elif ch == "ؤ":
            ch = "و"
        elif ch == "ئ":
            ch = "ي"
        if unicodedata.category(ch).startswith(("L", "N")):
            out.append(ch)
        else:
            out.append(" ")
    return " ".join("".join(out).split())


def match_tokens(value: str) -> list[str]:
    return match_identity(value).split()


def exact_word_span(source_arabic: str, core_arabic: str) -> bool:
    left = match_identity(source_arabic)
    right = match_identity(core_arabic)
    if not left or not right:
        return False
    shorter, longer = (left, right) if len(left) <= len(right) else (right, left)
    if len(shorter.replace(" ", "")) < 18:
        return False
    return f" {shorter} " in f" {longer} "


def _ngrams(tokens: list[str], size: int = 5) -> set[tuple[str, ...]]:
    if len(tokens) < size:
        return set()
    return {tuple(tokens[i:i + size]) for i in range(len(tokens) - size + 1)}


def _lexical_score(source_tokens: list[str], core_tokens: list[str], gram_hits: int) -> dict:
    matcher = SequenceMatcher(None, source_tokens, core_tokens, autojunk=False)
    blocks = matcher.get_matching_blocks()
    matched = sum(block.size for block in blocks)
    longest = max((block.size for block in blocks), default=0)
    coverage = matched / max(1, len(source_tokens))
    source_unique = set(source_tokens)
    core_unique = set(core_tokens)
    token_coverage = len(source_unique & core_unique) / max(1, len(source_unique))
    # Coverage matters most; a long contiguous run protects against common isnad vocabulary.
    score = coverage * 0.58 + token_coverage * 0.22 + min(longest / 24.0, 1.0) * 0.20
    return {
        "score": score,
        "coverage": coverage,
        "token_coverage": token_coverage,
        "longest": longest,
        "gram_hits": gram_hits,
    }


def _build_core_index(core_records: dict[str, str]) -> dict:
    tokens_by_number = {}
    gram_index: dict[tuple[str, ...], list[str]] = {}
    for number, arabic in core_records.items():
        tokens = match_tokens(arabic)
        tokens_by_number[number] = tokens
        for gram in _ngrams(tokens, 5):
            gram_index.setdefault(gram, []).append(number)
    return {
        "records": core_records,
        "tokens": tokens_by_number,
        "grams": gram_index,
    }


def _best_collection_match(source_arabic: str, core_index: dict) -> dict:
    source_tokens = match_tokens(source_arabic)
    if len(source_tokens) < 5:
        return {"status": "too_short"}

    source_grams = _ngrams(source_tokens, 5)
    if not source_grams:
        return {"status": "too_short"}

    votes = Counter()
    for gram in source_grams:
        for number in core_index["grams"].get(gram, ()):
            votes[number] += 1
    # Ignore accidental single phrase hits. Compare detailed token alignment only on the
    # strongest lexical shortlist, so the full corpus is indexed once rather than rescanned.
    shortlist = [(hits, number) for number, hits in votes.items() if hits >= 2]
    if not shortlist:
        return {"status": "no_candidate"}
    shortlist.sort(key=lambda item: (-item[0], int(item[1])))
    shortlist = shortlist[:24]

    ranked = []
    for gram_hits, number in shortlist:
        metrics = _lexical_score(source_tokens, core_index["tokens"][number], gram_hits)
        ranked.append((metrics["score"], int(number), number, metrics))

    ranked.sort(key=lambda item: (-item[0], item[1]))
    best_score, _, best_number, best = ranked[0]
    second = ranked[1][3] if len(ranked) > 1 else None
    margin = best_score - (ranked[1][0] if len(ranked) > 1 else 0.0)

    exact = exact_word_span(source_arabic, core_index["records"][best_number])
    strong = (
        best["longest"] >= 8
        and best["gram_hits"] >= 3
        and (
            best["coverage"] >= 0.58
            or (best["coverage"] >= 0.42 and best["longest"] >= 12)
        )
        and best["token_coverage"] >= 0.58
    )
    unique = second is None or margin >= 0.055 or (
        best["coverage"] >= 0.72 and best["longest"] >= 14
    )
    if not exact and not (strong and unique):
        return {
            "status": "ambiguous" if len(ranked) > 1 else "weak",
            "best_number": best_number,
            "best": best,
            "second": second,
            "margin": margin,
        }

    return {
        "status": "exact" if exact else "lexical",
        "number": best_number,
        "best": best,
        "second": second,
        "margin": margin,
    }


def resolve_core_links(
    candidates: dict[tuple[str, str], list[dict]],
    core_records: dict[str, dict[str, str]],
) -> tuple[dict[tuple[str, str], dict], dict]:
    """Resolve HadeethEnc rows across numbering editions by Arabic identity, never by number alone."""
    by_collection: dict[str, dict[str, dict]] = {cid: {} for cid in CORE_IDS}
    for (collection_id, reference_number), items in candidates.items():
        for item in items:
            hid = item["hadeethenc_id"]
            existing = by_collection[collection_id].get(hid)
            if existing is None:
                existing = {
                    "hadeethenc_id": hid,
                    "arabic": item["arabic"],
                    "translations": item["translations"],
                    "reference_numbers": set(),
                }
                by_collection[collection_id][hid] = existing
            existing["reference_numbers"].add(reference_number)

    proposed: dict[tuple[str, str], list[dict]] = {}
    stats = {
        "matched_exact": {cid: 0 for cid in CORE_IDS},
        "matched_lexical": {cid: 0 for cid in CORE_IDS},
        "weak_or_missing": {cid: 0 for cid in CORE_IDS},
        "ambiguous": {cid: 0 for cid in CORE_IDS},
        "collisions": {cid: 0 for cid in CORE_IDS},
    }

    for collection_id in CORE_IDS:
        corpus = core_records.get(collection_id) or {}
        core_index = _build_core_index(corpus)
        for hid, item in by_collection[collection_id].items():
            match = _best_collection_match(item["arabic"], core_index)
            status = match["status"]
            if status not in {"exact", "lexical"}:
                stats["ambiguous" if status == "ambiguous" else "weak_or_missing"][collection_id] += 1
                continue
            number = match["number"]
            stats["matched_exact" if status == "exact" else "matched_lexical"][collection_id] += 1
            proposal = dict(item)
            proposal["core_number"] = number
            proposal["match"] = match
            proposed.setdefault((collection_id, number), []).append(proposal)

    resolved = {}
    for key, items in proposed.items():
        collection_id, number = key
        if len(items) != 1:
            stats["collisions"][collection_id] += 1
            continue
        item = items[0]
        hid = item["hadeethenc_id"]
        match = item["match"]
        resolved[key] = {
            "hadeethenc_id": hid,
            "reference_numbers": sorted(item["reference_numbers"], key=int),
            "match_method": match["status"],
            "match_metrics": match["best"],
            "translations": item["translations"],
        }

    stats["resolved_core_records"] = len(resolved)
    return resolved, stats


def load_reference_crosswalk() -> tuple[dict[str, list[tuple[str, str]]], dict]:
    if not CROSSWALK.is_file():
        raise ValueError("HadeethEnc reference crosswalk is missing")
    data = json.loads(CROSSWALK.read_text(encoding="utf-8"))
    if data.get("schema") != 1 or data.get("provider") != "HadeethEnc.com":
        raise ValueError("Unsupported HadeethEnc reference crosswalk")
    provenance = data.get("provenance") or {}
    for key in ("mirror_repository", "mirror_commit", "mirror_path", "mirror_blob_sha1", "origin"):
        if not str(provenance.get(key) or "").strip():
            raise ValueError(f"HadeethEnc reference crosswalk provenance missing {key}")
    if not re.fullmatch(r"[0-9a-f]{40}", str(provenance["mirror_commit"])):
        raise ValueError("HadeethEnc reference crosswalk has invalid upstream commit")
    if not re.fullmatch(r"[0-9a-f]{40}", str(provenance["mirror_blob_sha1"])):
        raise ValueError("HadeethEnc reference crosswalk has invalid upstream blob SHA")

    rows = data.get("rows")
    if not isinstance(rows, list) or not rows:
        raise ValueError("HadeethEnc reference crosswalk contains no rows")
    if int(data.get("rows_with_machine_refs") or 0) != len(rows):
        raise ValueError("HadeethEnc reference crosswalk row count mismatch")

    by_id: dict[str, list[tuple[str, str]]] = {}
    candidate_counts = {collection_id: 0 for collection_id in CORE_IDS}
    for row in rows:
        hid = str(row.get("id") or "").strip()
        if not re.fullmatch(r"\d+", hid) or hid in by_id:
            raise ValueError(f"Invalid/duplicate HadeethEnc crosswalk id {hid!r}")
        refs = row.get("refs")
        if not isinstance(refs, list) or not refs:
            raise ValueError(f"HadeethEnc crosswalk id {hid} has no references")
        parsed = []
        seen = set()
        for ref in refs:
            collection_id = str(ref.get("collection") or "").strip()
            number = str(ref.get("number") or "").strip()
            if collection_id not in CORE_IDS or not re.fullmatch(r"\d+", number) or int(number) < 1:
                raise ValueError(f"Invalid HadeethEnc crosswalk reference for id {hid}: {ref!r}")
            key = (collection_id, str(int(number)))
            if key in seen:
                raise ValueError(f"Duplicate HadeethEnc crosswalk reference for id {hid}: {key}")
            seen.add(key)
            parsed.append(key)
            candidate_counts[collection_id] += 1
        by_id[hid] = parsed

    declared_counts = data.get("collection_candidate_counts") or {}
    if {key: int(declared_counts.get(key, -1)) for key in CORE_IDS} != candidate_counts:
        raise ValueError("HadeethEnc reference crosswalk collection counts changed")

    return by_id, {
        "crosswalk_rows": len(rows),
        "crosswalk_candidate_counts": candidate_counts,
        "crosswalk_provenance": provenance,
        "crosswalk_sha256": sha256(CROSSWALK),
        "rows_source_count": int(data.get("rows_source_count") or 0),
    }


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

    crosswalk, crosswalk_stats = load_reference_crosswalk()
    extra_crosswalk_ids = sorted(set(crosswalk) - set(canonical), key=int)
    if extra_crosswalk_ids:
        raise ValueError(
            "HadeethEnc reference crosswalk has ids absent from the official Arabic workbook: "
            + ", ".join(extra_crosswalk_ids[:10])
        )

    candidates: dict[tuple[str, str], list[dict]] = {}
    referenced_rows = 0
    translated_rows = 0
    for hid in sorted(crosswalk, key=int):
        refs = crosswalk[hid]
        source = canonical[hid]
        referenced_rows += 1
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
        translated_rows += 1
        for key in refs:
            candidates.setdefault(key, []).append({
                "hadeethenc_id": hid,
                "arabic": source["arabic"],
                "translations": translations,
            })

    return candidates, {
        "candidate_reference_keys": len(candidates),
        "candidate_hadeethenc_rows": translated_rows,
        "reference_crosswalk_rows": referenced_rows,
        "versions": versions,
        **crosswalk_stats,
    }
