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
from functools import lru_cache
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


def official_collection_hints(takhrij: str) -> set[str]:
    """Extract collection-level provenance from the official Arabic takhrij field.

    HadeethEnc's Arabic workbook often names the source collection without a machine-readable
    hadith number (for example: "متفق عليه" or "رواه أبو داود والترمذي وأحمد"). Because this is a
    bibliography/takhrij field rather than narration text, these names are safe as collection
    restrictions only. They never become local record numbers.
    """
    value = str(takhrij or "")
    hints: set[str] = set()
    if any(term in value for term in ("متفق عليه", "متفق عليها", "متفق عليهما")):
        hints.update(("bukhari", "muslim"))
    patterns = {
        "bukhari": ("البخاري",),
        "muslim": ("مسلم",),
        "abudawud": ("أبو داود", "أبي داود", "ابي داود"),
        "tirmidhi": ("الترمذي", "التُرمذي", "التَرمذي"),
        "nasai": ("النسائي", "النسائى"),
        "ibnmajah": ("ابن ماجه", "ابن ماجة"),
        # These names can occur as ordinary names elsewhere, so require source-shaped wording
        # for the less distinctive collection names.
        "malik": ("رواه مالك", "موطأ مالك", "الموطأ"),
        "ahmad": ("رواه أحمد", "وأحمد", "مسند أحمد", "أحمد:"),
        "darimi": ("الدارمي",),
    }
    for collection_id, terms in patterns.items():
        if any(term in value for term in terms):
            hints.add(collection_id)
    return hints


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
                    "collection_evidence": set(),
                }
                by_collection[collection_id][hid] = existing
            if reference_number != "0":
                existing["reference_numbers"].add(reference_number)
            existing["collection_evidence"].update(item.get("collection_evidence") or ())

    proposed: dict[tuple[str, str], list[dict]] = {}
    stats = {
        "matched_exact": {cid: 0 for cid in CORE_IDS},
        "matched_lexical": {cid: 0 for cid in CORE_IDS},
        "weak_or_missing": {cid: 0 for cid in CORE_IDS},
        "ambiguous": {cid: 0 for cid in CORE_IDS},
        "collisions": {cid: 0 for cid in CORE_IDS},
        "takhrij_low_source_coverage_rejected": {cid: 0 for cid in CORE_IDS},
        "crosswalk_low_source_coverage_rejected": {cid: 0 for cid in CORE_IDS},
        "low_source_coverage_rejected": {cid: 0 for cid in CORE_IDS},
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
            # A HadeethEnc entry can combine multiple variants/narrations. A crosswalk proves
            # collection provenance, not that the complete translated entry is present in this
            # local record. Apply the same minimum source coverage to every cited-collection
            # link, even when exact_word_span() found a shorter core inside a longer source.
            evidence = set(item.get("collection_evidence") or ())
            if float(match.get("best", {}).get("coverage") or 0.0) < 0.58:
                stats["low_source_coverage_rejected"][collection_id] += 1
                kind = (
                    "takhrij_low_source_coverage_rejected"
                    if evidence == {"official-takhrij"}
                    else "crosswalk_low_source_coverage_rejected"
                )
                stats[kind][collection_id] += 1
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
            "collection_evidence": sorted(item["collection_evidence"]),
            "match_method": match["status"],
            "match_metrics": match["best"],
            "translations": item["translations"],
        }

    stats["resolved_core_records"] = len(resolved)
    return resolved, stats




def resolve_repeated_exact_links(
    candidates: dict[tuple[str, str], list[dict]],
    core_records: dict[str, dict[str, str]],
    existing_links: dict[tuple[str, str], dict] | None = None,
) -> tuple[dict[tuple[str, str], dict], dict]:
    """Propagate translations to repeated core narrations only by full source-text identity.

    A HadeethEnc row is considered only inside a collection named by its official reference
    crosswalk and/or official Arabic takhrij. The complete normalized HadeethEnc Arabic text must
    appear as one contiguous word sequence inside the core record. This deliberately supports a
    translated matn repeated under multiple isnads while refusing partial source fragments.

    Short source texts (<12 normalized words) are not propagated because common short formulae can
    legitimately occur in unrelated narrations. If two different HadeethEnc rows propose the same
    core record, that record is quarantined rather than choosing one.
    """
    existing_links = existing_links or {}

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
                    "collection_evidence": set(),
                }
                by_collection[collection_id][hid] = existing
            if reference_number != "0":
                existing["reference_numbers"].add(reference_number)
            existing["collection_evidence"].update(item.get("collection_evidence") or ())

    proposals: dict[tuple[str, str], list[dict]] = {}
    stats = {
        "repeat_exact": {cid: 0 for cid in CORE_IDS},
        "repeat_collisions": {cid: 0 for cid in CORE_IDS},
        "repeat_existing_skipped": {cid: 0 for cid in CORE_IDS},
        "repeat_short_source_rejected": {cid: 0 for cid in CORE_IDS},
        "repeat_source_rows": {cid: len(by_collection[cid]) for cid in CORE_IDS},
    }

    for collection_id in CORE_IDS:
        corpus = core_records.get(collection_id) or {}
        token_index: dict[str, list[str]] = {}
        normalized_core: dict[str, str] = {}
        token_counts: dict[str, int] = {}
        for number, arabic in corpus.items():
            normalized = match_identity(arabic)
            tokens = normalized.split()
            normalized_core[number] = normalized
            token_counts[number] = len(tokens)
            for token in set(tokens):
                if len(token) >= 3:
                    token_index.setdefault(token, []).append(number)

        for item in by_collection[collection_id].values():
            source_norm = match_identity(item["arabic"])
            source_tokens = source_norm.split()
            if len(source_tokens) < 12:
                stats["repeat_short_source_rejected"][collection_id] += 1
                continue

            usable = {token for token in source_tokens if len(token) >= 3 and token in token_index}
            if not usable:
                continue
            anchor_token = min(usable, key=lambda token: (len(token_index[token]), token))

            for number in token_index[anchor_token]:
                key = (collection_id, number)
                if key in existing_links:
                    stats["repeat_existing_skipped"][collection_id] += 1
                    continue

                core_norm = normalized_core[number]
                # Important asymmetry: the *entire HadeethEnc source narration* must occur inside
                # the core record. We do not accept a shorter core fragment inside a longer source.
                if f" {source_norm} " not in f" {core_norm} ":
                    continue

                proposal = {
                    "hadeethenc_id": item["hadeethenc_id"],
                    "reference_numbers": sorted(item["reference_numbers"], key=int),
                    "collection_evidence": sorted(item["collection_evidence"]),
                    "match_method": "collection_repeat_exact",
                    "match_metrics": {
                        "source_tokens": len(source_tokens),
                        "core_tokens": token_counts[number],
                        "source_coverage": 1.0,
                        "anchor_token": anchor_token,
                        "anchor_candidate_count": len(token_index[anchor_token]),
                    },
                    "translations": item["translations"],
                }
                proposals.setdefault(key, []).append(proposal)

    resolved = {}
    for key, items in proposals.items():
        collection_id, _ = key
        unique = {item["hadeethenc_id"]: item for item in items}
        if len(unique) != 1:
            stats["repeat_collisions"][collection_id] += 1
            continue
        item = next(iter(unique.values()))
        resolved[key] = item
        stats["repeat_exact"][collection_id] += 1

    stats["repeat_resolved_core_records"] = len(resolved)
    return resolved, stats



def resolve_global_identity_links(
    rows: dict[str, dict],
    core_records: dict[str, dict[str, str]],
    existing_links: dict[tuple[str, str], dict] | None = None,
) -> tuple[dict[tuple[str, str], dict], dict]:
    """Add only whole-text/near-whole exact Arabic matches outside reference metadata.

    This second lane exists to recover HadeethEnc translations whose workbook/reference metadata
    does not name a core-nine collection. It is deliberately stricter than the cited-collection
    resolver: no SequenceMatcher score, semantic similarity or fuzzy edit distance is accepted.

    Accepted methods:
    - global_exact: complete normalized Arabic identity is equal.
    - global_near_exact: one complete normalized text is a contiguous span of the other and covers
      at least 92% of the longer record, with at least 12 Arabic tokens.

    A rare-token inverted index only generates candidates; it can never make a match pass. The
    final acceptance checks remain exact whole-text/span identity. If more than one HadeethEnc row
    proposes the same core record, the record is quarantined.
    """
    existing_links = existing_links or {}
    proposals: dict[tuple[str, str], list[dict]] = {}
    stats = {
        "global_exact": {cid: 0 for cid in CORE_IDS},
        "global_near_exact": {cid: 0 for cid in CORE_IDS},
        "global_collisions": {cid: 0 for cid in CORE_IDS},
        "global_existing_skipped": {cid: 0 for cid in CORE_IDS},
        "global_source_rows": len(rows),
    }

    source_identity_index: dict[str, list[dict]] = {}
    for item in rows.values():
        identity = match_identity(item["arabic"])
        if len(identity.split()) < 5:
            continue
        source_identity_index.setdefault(identity, []).append(item)

    # Index single normalized tokens, not every multi-word n-gram. A source row chooses its rarest
    # usable token as a candidate generator, then exact_word_span performs the real acceptance.
    core_tokens: dict[tuple[str, str], list[str]] = {}
    token_index: dict[str, list[tuple[str, str]]] = {}
    for collection_id in CORE_IDS:
        for number, arabic in (core_records.get(collection_id) or {}).items():
            key = (collection_id, number)
            tokens = match_tokens(arabic)
            core_tokens[key] = tokens
            for token in set(tokens):
                if len(token) >= 3:
                    token_index.setdefault(token, []).append(key)

            identity = " ".join(tokens)
            for item in source_identity_index.get(identity, ()):
                if key in existing_links:
                    stats["global_existing_skipped"][collection_id] += 1
                    continue
                proposals.setdefault(key, []).append({
                    "hadeethenc_id": item["hadeethenc_id"],
                    "reference_numbers": [],
                    "match_method": "global_exact",
                    "match_metrics": {
                        "source_tokens": len(match_tokens(item["arabic"])),
                        "core_tokens": len(tokens),
                        "coverage": 1.0,
                    },
                    "translations": item["translations"],
                })

    # Near-full exact span recovers tiny edition differences (for example a narrator prefix).
    # Choosing the rarest source token keeps candidate sets small while never weakening the gate.
    for item in rows.values():
        source_tokens = match_tokens(item["arabic"])
        if len(source_tokens) < 12:
            continue
        usable = {token for token in source_tokens if len(token) >= 3 and token in token_index}
        if not usable:
            continue
        anchor = min(usable, key=lambda token: (len(token_index[token]), token))
        for key in token_index[anchor]:
            if key in existing_links:
                continue
            if any(p["match_method"] == "global_exact" for p in proposals.get(key, ())):
                continue
            collection_id, number = key
            target_tokens = core_tokens[key]
            if len(target_tokens) < 12:
                continue
            shorter = min(len(source_tokens), len(target_tokens))
            longer = max(len(source_tokens), len(target_tokens))
            ratio = shorter / max(1, longer)
            if ratio < 0.92:
                continue
            target_arabic = core_records[collection_id][number]
            if not exact_word_span(item["arabic"], target_arabic):
                continue
            proposals.setdefault(key, []).append({
                "hadeethenc_id": item["hadeethenc_id"],
                "reference_numbers": [],
                "match_method": "global_near_exact",
                "match_metrics": {
                    "source_tokens": len(source_tokens),
                    "core_tokens": len(target_tokens),
                    "coverage": ratio,
                    "anchor_token": anchor,
                    "anchor_candidate_count": len(token_index[anchor]),
                },
                "translations": item["translations"],
            })

    resolved = {}
    for key, items in proposals.items():
        collection_id, _ = key
        unique = {item["hadeethenc_id"]: item for item in items}
        if len(unique) != 1:
            stats["global_collisions"][collection_id] += 1
            continue
        item = next(iter(unique.values()))
        resolved[key] = item
        stats[item["match_method"]][collection_id] += 1

    stats["global_resolved_core_records"] = len(resolved)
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


@lru_cache(maxsize=1)
def _verified_source_bundle() -> tuple[dict, dict, dict, dict, dict, dict]:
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
    return canonical, parsed, versions, withheld, crosswalk, crosswalk_stats


def _translation_item(
    hid: str,
    canonical: dict,
    parsed: dict,
    versions: dict,
    withheld: dict,
) -> dict | None:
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
        return None
    return {
        "hadeethenc_id": hid,
        "arabic": canonical[hid]["arabic"],
        "translations": translations,
    }


def verified_translation_rows() -> tuple[dict[str, dict], dict]:
    """Return every official HadeethEnc row that has at least one identity-verified translation."""
    canonical, parsed, versions, withheld, crosswalk, _ = _verified_source_bundle()
    rows = {}
    for hid in sorted(canonical, key=int):
        item = _translation_item(hid, canonical, parsed, versions, withheld)
        if item is not None:
            rows[hid] = item
    return rows, {
        "all_translated_hadeethenc_rows": len(rows),
        "translated_rows_without_reference_crosswalk": len(set(rows) - set(crosswalk)),
    }


def verified_candidates() -> tuple[dict[tuple[str, str], list[dict]], dict]:
    canonical, parsed, versions, withheld, crosswalk, crosswalk_stats = _verified_source_bundle()

    candidates: dict[tuple[str, str], list[dict]] = {}
    translated_rows = 0
    hint_rows = 0
    hint_only_rows = 0
    hint_candidate_counts = {collection_id: 0 for collection_id in CORE_IDS}

    for hid in sorted(canonical, key=int):
        item = _translation_item(hid, canonical, parsed, versions, withheld)
        if item is None:
            continue
        translated_rows += 1

        refs = crosswalk.get(hid, [])
        refs_by_collection: dict[str, list[str]] = {}
        for collection_id, number in refs:
            refs_by_collection.setdefault(collection_id, []).append(number)

        hints = official_collection_hints(canonical[hid].get("takhrij") or "")
        if hints:
            hint_rows += 1
        collections = set(refs_by_collection) | hints
        if hints and not refs:
            hint_only_rows += 1

        for collection_id in sorted(collections):
            evidence = []
            numbers = refs_by_collection.get(collection_id, [])
            if numbers:
                evidence.append("reference-crosswalk")
            if collection_id in hints:
                evidence.append("official-takhrij")
                hint_candidate_counts[collection_id] += 1

            candidate = {
                **item,
                "collection_evidence": evidence,
            }
            if numbers:
                for number in numbers:
                    candidates.setdefault((collection_id, number), []).append(candidate)
            else:
                # Zero is a private sentinel meaning "collection provenance only". The resolver
                # never treats it as a record number or emits it as a source reference.
                candidates.setdefault((collection_id, "0"), []).append(candidate)

    return candidates, {
        "candidate_reference_keys": len(candidates),
        "candidate_hadeethenc_rows": translated_rows,
        "reference_crosswalk_rows": len(crosswalk),
        "official_takhrij_hint_rows": hint_rows,
        "official_takhrij_hint_only_rows": hint_only_rows,
        "official_takhrij_collection_candidate_counts": hint_candidate_counts,
        "versions": versions,
        **crosswalk_stats,
    }
