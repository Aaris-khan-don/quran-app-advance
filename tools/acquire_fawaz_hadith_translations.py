#!/usr/bin/env python3
"""One-time acquisition of Arabic-verified English/Urdu Hadith translations.

This maintainer tool may use the network. Normal Android/content builds MUST NOT run it.

Source text/translation editions come from fawazahmed0/hadith-api at one pinned Git commit.
The same maintainer's Hugging Face dataset release declares CC0-1.0 and identifies that GitHub
repository as its source; the dataset card is archived with this snapshot as a permission/license
artifact.

Translations are never joined to Aaris core records by number alone. Each source Arabic narration
must map to exactly one local Open-Hadith-Data narration through deterministic Arabic lexical
identity. Ambiguous, short, split/merge, collision, or weak rows are withheld.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from prepare_open_hadith_data import plain_records, source_paths  # noqa: E402
from hadeethenc_core_links import (  # noqa: E402
    _best_collection_match,
    _build_core_index,
    match_identity,
    match_tokens,
)

UPSTREAM_REPO = "https://github.com/fawazahmed0/hadith-api"
UPSTREAM_COMMIT = "df57907be35291c91ad6a6691180e22ca9920784"
RAW_BASE = (
    "https://raw.githubusercontent.com/fawazahmed0/hadith-api/"
    + UPSTREAM_COMMIT
)
HF_DATASET = "https://huggingface.co/datasets/fawazahmed0/hadith-data"
HF_API = "https://huggingface.co/api/datasets/fawazahmed0/hadith-data"
HF_CARD = "https://huggingface.co/datasets/fawazahmed0/hadith-data/raw/main/README.md"

DEFAULT_CORE = ROOT / "source-vault" / "hadith" / "open-hadith-data"
DEFAULT_OUTPUT = ROOT / "source-vault" / "hadith" / "fawaz-hadith-data" / "current"

COLLECTIONS = (
    "bukhari",
    "muslim",
    "abudawud",
    "tirmidhi",
    "nasai",
    "ibnmajah",
    "malik",
)
LANGUAGES = {
    "en": "eng",
    "ur": "urd",
}
MIN_SOURCE_ROWS = {
    "bukhari": 7000,
    "muslim": 5000,
    "abudawud": 4500,
    "tirmidhi": 3800,
    "nasai": 5500,
    "ibnmajah": 4200,
    "malik": 1700,
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_path(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Aaris-Quran-SourceVault/1.0 (+https://github.com/Aaris-khan/quran-app-advance)"
        },
    )
    with urllib.request.urlopen(req, timeout=180) as response:
        data = response.read()
    if not data:
        raise ValueError("Empty download: " + url)
    return data


def canonical_number(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return format(value, ".12g")
    value = str(value).strip()
    if re.fullmatch(r"\d+\.0+", value):
        return value.split(".", 1)[0]
    return value


def canonical_reference(row: dict) -> tuple[str, str]:
    ref = row.get("reference") or {}
    return canonical_number(ref.get("book")), canonical_number(ref.get("hadith"))


def load_edition(raw: bytes, expected_name: str) -> tuple[dict, dict[str, dict]]:
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("hadiths"), list):
        raise ValueError("Malformed edition " + expected_name)
    rows = {}
    for item in data["hadiths"]:
        if not isinstance(item, dict):
            raise ValueError("Non-object row in " + expected_name)
        number = canonical_number(item.get("hadithnumber"))
        if not number or number in rows:
            raise ValueError("Invalid/duplicate hadithnumber in " + expected_name + ": " + repr(number))
        rows[number] = item
    return data.get("metadata") or {}, rows


def load_core(source: Path, inventory: dict) -> dict[str, dict[str, str]]:
    result = {}
    for collection_id in COLLECTIONS:
        meta = inventory["collections"][collection_id]
        result[collection_id] = plain_records(source_paths(source, str(meta["local"])))
    return result


def text_value(row: dict | None) -> str:
    return re.sub(r"\s+", " ", str((row or {}).get("text") or "")).strip()


def same_pair(arabic: dict, translation: dict) -> bool:
    if canonical_number(arabic.get("hadithnumber")) != canonical_number(translation.get("hadithnumber")):
        return False
    ar_ref = canonical_reference(arabic)
    tr_ref = canonical_reference(translation)
    if ar_ref != ("", "") and tr_ref != ("", "") and ar_ref != tr_ref:
        return False
    ar_num = canonical_number(arabic.get("arabicnumber"))
    tr_num = canonical_number(translation.get("arabicnumber"))
    if ar_num and tr_num and ar_num != tr_num:
        return False
    return True


def accepted_core_match(source_arabic: str, core_index: dict) -> tuple[str | None, dict]:
    match = _best_collection_match(source_arabic, core_index)
    if match.get("status") not in {"exact", "lexical"}:
        return None, match

    number = str(match["number"])
    source_tokens = match_tokens(source_arabic)
    core_tokens = match_tokens(core_index["records"][number])
    if len(source_tokens) < 5 or len(core_tokens) < 5:
        return None, {**match, "status": "too_short_after_match"}

    length_ratio = min(len(source_tokens), len(core_tokens)) / max(len(source_tokens), len(core_tokens))
    second = match.get("second")
    margin = float(match.get("margin") or 0.0)
    unique = second is None or margin >= 0.055

    # Exact spans can still be repeated in a collection. Accept a non-unique exact span only
    # when the source edition and local corpus independently agree on the same record number and
    # the complete normalized Arabic strings are equal.
    if match["status"] == "exact" and not unique:
        source_number = canonical_number(match.get("_source_hadithnumber"))
        exact_equal = match_identity(source_arabic) == match_identity(core_index["records"][number])
        if not (exact_equal and source_number == number):
            return None, {**match, "status": "ambiguous_exact"}

    if match["status"] == "lexical" and length_ratio < 0.72:
        return None, {**match, "status": "low_length_coverage", "length_ratio": length_ratio}

    return number, {**match, "length_ratio": length_ratio}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--core-source", type=Path, default=DEFAULT_CORE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--captured-on", default="2026-09-27")
    args = parser.parse_args()

    core_source = args.core_source.resolve()
    output = args.output.resolve()
    inventory = json.loads((core_source / "SOURCE.json").read_text(encoding="utf-8"))
    core = load_core(core_source, inventory)
    indexes = {collection_id: _build_core_index(core[collection_id]) for collection_id in COLLECTIONS}

    license_bytes = fetch(RAW_BASE + "/LICENSE")
    refs_bytes = fetch(RAW_BASE + "/References.md")
    editions_bytes = fetch(RAW_BASE + "/editions.json")
    hf_api_bytes = fetch(HF_API)
    hf_card_bytes = fetch(HF_CARD)
    hf_meta = json.loads(hf_api_bytes.decode("utf-8"))
    hf_card = hf_card_bytes.decode("utf-8", errors="strict")
    if "license: cc0-1.0" not in hf_card.lower():
        raise ValueError("Hugging Face dataset card no longer declares cc0-1.0")
    if "source: https://github.com/fawazahmed0/hadith-api" not in hf_card:
        raise ValueError("Hugging Face dataset card no longer identifies hadith-api as its source")

    source_hashes = {
        "LICENSE": sha256_bytes(license_bytes),
        "References.md": sha256_bytes(refs_bytes),
        "editions.json": sha256_bytes(editions_bytes),
        "huggingface_api": sha256_bytes(hf_api_bytes),
        "huggingface_dataset_card": sha256_bytes(hf_card_bytes),
    }
    source_sizes = {}
    normalized: dict[tuple[str, str], list[dict]] = {}
    stats = {}

    for collection_id in COLLECTIONS:
        arabic_name = "ara-" + collection_id
        arabic_url = RAW_BASE + "/editions/" + arabic_name + ".json"
        arabic_bytes = fetch(arabic_url)
        source_hashes["editions/" + arabic_name + ".json"] = sha256_bytes(arabic_bytes)
        source_sizes["editions/" + arabic_name + ".json"] = len(arabic_bytes)
        _, arabic_rows = load_edition(arabic_bytes, arabic_name)
        if len(arabic_rows) < MIN_SOURCE_ROWS[collection_id]:
            raise ValueError(
                collection_id + ": suspiciously low Arabic source rows " + str(len(arabic_rows))
            )

        translation_rows = {}
        for language, prefix in LANGUAGES.items():
            name = prefix + "-" + collection_id
            url = RAW_BASE + "/editions/" + name + ".json"
            payload = fetch(url)
            source_hashes["editions/" + name + ".json"] = sha256_bytes(payload)
            source_sizes["editions/" + name + ".json"] = len(payload)
            _, rows = load_edition(payload, name)
            translation_rows[language] = rows

        proposals: dict[tuple[str, str], list[dict]] = defaultdict(list)
        collection_stats = defaultdict(int)

        for source_number, arabic_row in arabic_rows.items():
            arabic_text = text_value(arabic_row)
            if not arabic_text:
                collection_stats["arabic_empty"] += 1
                continue

            match_probe = _best_collection_match(arabic_text, indexes[collection_id])
            match_probe["_source_hadithnumber"] = source_number
            # Reuse the guarded post-match policy without rescanning the corpus.
            if match_probe.get("status") not in {"exact", "lexical"}:
                collection_stats["arabic_unmatched"] += 1
                continue
            core_number = str(match_probe["number"])
            source_tokens = match_tokens(arabic_text)
            core_tokens = match_tokens(core[collection_id][core_number])
            if len(source_tokens) < 5 or len(core_tokens) < 5:
                collection_stats["arabic_too_short"] += 1
                continue
            length_ratio = min(len(source_tokens), len(core_tokens)) / max(
                len(source_tokens), len(core_tokens)
            )
            second = match_probe.get("second")
            margin = float(match_probe.get("margin") or 0.0)
            unique = second is None or margin >= 0.055
            if match_probe["status"] == "exact" and not unique:
                exact_equal = match_identity(arabic_text) == match_identity(
                    core[collection_id][core_number]
                )
                if not (exact_equal and source_number == core_number):
                    collection_stats["ambiguous_exact"] += 1
                    continue
            if match_probe["status"] == "lexical" and length_ratio < 0.72:
                collection_stats["low_length_coverage"] += 1
                continue

            collection_stats["arabic_matched_" + match_probe["status"]] += 1

            for language in LANGUAGES:
                tr = translation_rows[language].get(source_number)
                text = text_value(tr)
                if tr is None or not text:
                    collection_stats[language + "_missing_or_empty"] += 1
                    continue
                if not same_pair(arabic_row, tr):
                    collection_stats[language + "_pair_mismatch"] += 1
                    continue

                row = {
                    "collection": collection_id,
                    "core_record_number": core_number,
                    "language": language,
                    "text": text,
                    "source": "fawazahmed0/hadith-api",
                    "source_commit": UPSTREAM_COMMIT,
                    "source_edition": (
                        ("eng-" if language == "en" else "urd-") + collection_id
                    ),
                    "source_hadithnumber": source_number,
                    "source_arabicnumber": canonical_number(arabic_row.get("arabicnumber")),
                    "source_reference": {
                        "book": canonical_reference(arabic_row)[0],
                        "hadith": canonical_reference(arabic_row)[1],
                    },
                    "verification": {
                        "arabic_match_method": match_probe["status"],
                        "arabic_match_metrics": match_probe.get("best"),
                        "arabic_match_margin": margin,
                        "arabic_length_ratio": length_ratio,
                        "source_arabic_sha256": hashlib.sha256(
                            match_identity(arabic_text).encode("utf-8")
                        ).hexdigest(),
                        "core_arabic_sha256": hashlib.sha256(
                            match_identity(core[collection_id][core_number]).encode("utf-8")
                        ).hexdigest(),
                        "translation_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    },
                }
                proposals[(core_number, language)].append(row)

        for language in LANGUAGES:
            accepted = []
            for core_number in sorted(core[collection_id], key=int):
                items = proposals.get((core_number, language), [])
                if len(items) == 1:
                    accepted.append(items[0])
                elif len(items) > 1:
                    collection_stats[language + "_collision_quarantined"] += 1
            normalized[(collection_id, language)] = accepted
            collection_stats[language + "_accepted"] = len(accepted)

        stats[collection_id] = dict(sorted(collection_stats.items()))

    total_rows = sum(len(rows) for rows in normalized.values())
    if total_rows < 15000:
        raise ValueError("Suspiciously low total translation coverage: " + str(total_rows))

    if output.exists():
        shutil.rmtree(output)
    translations_dir = output / "translations"
    translations_dir.mkdir(parents=True)

    files = {}
    for (collection_id, language), rows in normalized.items():
        path = translations_dir / (collection_id + "." + language + ".jsonl")
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
        files[str(path.relative_to(output))] = {
            "sha256": sha256_path(path),
            "records": len(rows),
        }

    (output / "UPSTREAM_LICENSE.txt").write_bytes(license_bytes)
    (output / "UPSTREAM_REFERENCES.md").write_bytes(refs_bytes)
    (output / "HUGGINGFACE_DATASET_CARD.md").write_bytes(hf_card_bytes)

    files["UPSTREAM_LICENSE.txt"] = {
        "sha256": sha256_path(output / "UPSTREAM_LICENSE.txt"),
        "records": 0,
    }
    files["UPSTREAM_REFERENCES.md"] = {
        "sha256": sha256_path(output / "UPSTREAM_REFERENCES.md"),
        "records": 0,
    }
    files["HUGGINGFACE_DATASET_CARD.md"] = {
        "sha256": sha256_path(output / "HUGGINGFACE_DATASET_CARD.md"),
        "records": 0,
    }

    manifest = {
        "schema": 1,
        "provider": "fawazahmed0/hadith-api",
        "provider_repository": UPSTREAM_REPO,
        "provider_commit": UPSTREAM_COMMIT,
        "captured_on": args.captured_on,
        "languages": ["en", "ur"],
        "collections": list(COLLECTIONS),
        "runtime_network_required": False,
        "normal_build_network_required": False,
        "redistribution_basis": {
            "github_repository_license": "Unlicense/public-domain dedication",
            "huggingface_dataset": HF_DATASET,
            "huggingface_dataset_license": "cc0-1.0",
            "huggingface_dataset_revision": hf_meta.get("sha"),
            "note": (
                "The same maintainer publishes hadith-data with license cc0-1.0 and its dataset "
                "card identifies fawazahmed0/hadith-api as the source. The exact GitHub source "
                "commit used for this snapshot is pinned separately."
            ),
        },
        "source_hashes": source_hashes,
        "source_sizes": source_sizes,
        "files": files,
        "translation_record_count": total_rows,
        "stats": stats,
        "verification_policy": (
            "Arabic source row and translation row must share the edition hadith number and "
            "agree on book/in-book reference and arabicnumber when both exist. The Arabic source "
            "must then map to one pinned local Open-Hadith-Data record using deterministic "
            "five-token lexical identity. Non-unique exact matches are accepted only when complete "
            "normalized Arabic is equal and source/local record numbers independently agree. "
            "Lexical matches require >=72% source/core token-length ratio. Collisions, short, "
            "ambiguous, weak, empty, split/merge and pair-mismatch rows are withheld. Number-only "
            "mapping and semantic/AI mapping are forbidden."
        ),
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / "README.md").write_text(
        "# Arabic-verified multilingual Hadith translation snapshot\n\n"
        "This directory is a checked-in, build-local snapshot. It was acquired once from the "
        "pinned fawazahmed0/hadith-api Git commit recorded in manifest.json. English and Urdu "
        "translations are retained only after deterministic Arabic identity mapping to Aaris's "
        "pinned Open-Hadith-Data core. Normal app/content builds never contact GitHub, jsDelivr, "
        "Hugging Face, or any Hadith API. Ambiguous mappings are withheld.\n",
        encoding="utf-8",
    )

    print(json.dumps({
        "provider_commit": UPSTREAM_COMMIT,
        "translation_record_count": total_rows,
        "stats": stats,
        "output": str(output),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
