#!/usr/bin/env python3
"""Acquire conservative local English fallbacks from a pinned bilingual dataset.

Maintainer-only acquisition. Normal Android/content builds never execute this tool.
With --dataset-file and --dataset-card-file it performs no network requests. The
pinned source contains 3,406 Darimi Arabic records with EMPTY English;
this is a source coverage limitation, not a collection selector failure.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from prepare_open_hadith_data import git_blob_sha1, plain_records, source_paths
from hadeethenc_core_links import _best_collection_match, _build_core_index, match_identity, match_tokens
from hadith_translation_identity import (
    alignment_metrics, ngrams, sufficient_uniqueness_margin, verify_pair,
)

DATASET = "gurgutan/sunnah_ar_en_dataset"
REVISION = "a498ab95ef469a0573b7c8255882cfc90aeb5c3d"
DATA_URL = f"https://huggingface.co/datasets/{DATASET}/resolve/{REVISION}/sunnah_ar_en_dataset.jsonl.gz"
README_URL = f"https://huggingface.co/datasets/{DATASET}/raw/{REVISION}/README.md"
EXPECTED_DATA_SHA256 = "0f0fe24dde26c0f531cae220f5160865022cfd0d63acaf9a4166c6b55ef50a61"
EXPECTED_DATA_BYTES = 16684525
EXPECTED_CARD_SHA256 = "a90df98048bc1f6262b38907237da329eb6c32a9a62f589b021d36147c06d07d"
EXPECTED_CORE_SOURCE_SHA256 = "c679ed4e50f0ac93fee81a17b5580a493cc51c7e3e6a2139d18e294fbe05b2b1"
CORE = ROOT / "source-vault" / "hadith" / "open-hadith-data"
OUT = ROOT / "source-vault" / "hadith" / "gurgutan-sunnah-ar-en" / "ahmad-darimi-en"
TARGETS = {
    8: ("Musnad Ahmad ibn Hanbal", "ahmad"),
    9: ("Sunan al-Darimi", "darimi"),
}
EXPECTED_DIAGNOSTICS = {
    "ahmad": {"selected_rows": 1374, "empty_arabic_rows": 0, "empty_english_rows": 15, "usable_rows": 1359},
    "darimi": {"selected_rows": 3406, "empty_arabic_rows": 0, "empty_english_rows": 3406, "usable_rows": 0},
}
EXPECTED_ACCEPTED = {"ahmad": 1337, "darimi": 0}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        data = response.read()
    if not data:
        raise ValueError("Empty download: " + url)
    return data


def clean(value) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"Expected source text, got {type(value).__name__}")
    return re.sub(r"\s+", " ", value).strip()


def target_collection(row):
    raw_id = row.get("book_id")
    if isinstance(raw_id, bool):
        return None
    if isinstance(raw_id, int):
        book_id = raw_id
    elif isinstance(raw_id, str) and re.fullmatch(r"[0-9]+", raw_id.strip()):
        book_id = int(raw_id)
    else:
        return None
    target = TARGETS.get(book_id)
    if target is None:
        return None
    expected_title, collection = target
    title = clean(row.get("book_title_en"))
    if title != expected_title:
        raise ValueError(f"Target id/title conflict: book_id={raw_id!r}, title={title!r}")
    return collection


def select_source_rows(raw):
    selected = {collection: [] for _, collection in TARGETS.values()}
    diagnostics = {
        collection: {key: 0 for key in expected}
        for collection, expected in EXPECTED_DIAGNOSTICS.items()
    }
    samples = {collection: [] for collection in diagnostics}
    with gzip.GzipFile(fileobj=io.BytesIO(raw), mode="rb") as archive:
        for line_no, line in enumerate(archive, 1):
            if not line.strip():
                continue
            row = json.loads(line.decode("utf-8"))
            collection = target_collection(row)
            if collection is None:
                continue
            counts = diagnostics[collection]
            counts["selected_rows"] += 1
            arabic, english = clean(row.get("hadith_text_ar")), clean(row.get("hadith_text_en"))
            counts["empty_arabic_rows"] += int(not arabic)
            counts["empty_english_rows"] += int(not english)
            if len(samples[collection]) < 3:
                samples[collection].append({
                    "dataset_line": line_no,
                    "keys": sorted(row),
                    "book_id_repr": repr(row.get("book_id")),
                    "book_id_type": type(row.get("book_id")).__name__,
                    "book_title_en_repr": repr(row.get("book_title_en")),
                    "hadith_text_en_repr": repr(row.get("hadith_text_en")),
                    "hadith_narrator_en_repr": repr(row.get("hadith_narrator_en")),
                    "hadith_uid": row.get("hadith_uid"),
                })
            if not arabic or not english:
                continue
            counts["usable_rows"] += 1
            selected[collection].append({
                "arabic": arabic, "text": english, "dataset_line": line_no,
                "book_id": row["book_id"], "book_title_en": row["book_title_en"],
                "hadith_uid": row.get("hadith_uid"),
                "hadith_book_id": row.get("hadith_book_id"),
                "hadith_chapter_id": row.get("hadith_chapter_id"),
                "chapter_name_en": clean(row.get("hadith_chapter_name_en")),
                "narrator_en": clean(row.get("hadith_narrator_en")),
            })
    return selected, diagnostics, samples


def load_core(collection, inventory):
    meta = inventory["collections"][collection]
    paths = source_paths(CORE, str(meta["local"]))
    if git_blob_sha1(paths) != meta["git_blob_sha1"]:
        raise ValueError(f"Pinned core Arabic changed: {collection}")
    records = plain_records(paths)
    if len(records) != meta["expected_record_count"]:
        raise ValueError(f"Pinned core count changed: {collection}")
    return records, [{"path": str(path.relative_to(CORE)), "sha256": sha(path.read_bytes())} for path in paths]


def strict_collection_match(source_arabic, core_index, identity_index):
    """Use the existing matcher for diagnostics; enforce separate full-record gates."""
    original = _best_collection_match(source_arabic, core_index)
    identical = identity_index.get(match_identity(source_arabic), ())
    if len(identical) > 1:
        return {"status": "ambiguous_exact"}
    if len(identical) == 1:
        number = identical[0]
        metrics = verify_pair(source_arabic, core_index["records"][number])
        if metrics is None:
            return {"status": "too_short"}
        return {"status": "exact", "number": number, "metrics": metrics,
                "margin": None, "original_status": original["status"]}

    source_tokens = match_tokens(source_arabic)
    source_grams = ngrams(source_tokens)
    if not source_grams:
        return {"status": "too_short"}
    votes = Counter()
    for gram in source_grams:
        votes.update(core_index["grams"].get(gram, ()))
    # Every accepted candidate needs >=80% source five-gram coverage. Score
    # runner-ups down to 50% to catch near-duplicate variants. Do not rely on
    # the existing matcher's capped shortlist or permissive uniqueness exemption.
    ranked = []
    for number, hits in votes.items():
        if hits / len(source_grams) < 0.50:
            continue
        tokens = core_index["tokens"][number]
        metrics = alignment_metrics(source_tokens, tokens)
        accepted = verify_pair(source_arabic, core_index["records"][number])
        ranked.append((metrics["score"], int(number), number, accepted))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    if not ranked or ranked[0][3] is None:
        return {"status": "weak_or_split_merge", "original_status": original["status"]}
    score, _, number, metrics = ranked[0]
    margin = score - (ranked[1][0] if len(ranked) > 1 else 0.0)
    if not sufficient_uniqueness_margin(margin):
        return {"status": "ambiguous_lexical", "original_status": original["status"]}
    return {"status": "lexical", "number": number, "metrics": metrics,
            "margin": margin, "original_status": original["status"]}


def acquire_rows(source_rows, inventory):
    accepted, stats, files = [], {}, []
    for collection in ("ahmad", "darimi"):
        core, core_files = load_core(collection, inventory)
        files.extend(core_files)
        counts = Counter({"usable_source_rows": len(source_rows[collection])})
        if not source_rows[collection]:
            stats[collection] = {**counts, "accepted_rows": 0}
            continue
        index = _build_core_index(core)
        identities = defaultdict(list)
        for number, arabic in core.items():
            identities[match_identity(arabic)].append(number)
        proposals = defaultdict(list)
        for row in source_rows[collection]:
            match = strict_collection_match(row["arabic"], index, identities)
            if match["status"] not in {"exact", "lexical"}:
                counts[match["status"]] += 1
                continue
            number = match["number"]
            counts["matched_" + match["status"]] += 1
            proposals[number].append({
                "collection": collection, "core_record_number": number,
                "language": "en", "text": row["text"],
                "source": DATASET, "source_revision": REVISION,
                "source_arabic": row["arabic"],
                "source_dataset_line": row["dataset_line"],
                "source_book_id": row["book_id"],
                "source_book_title_en": row["book_title_en"],
                "source_hadith_uid": row["hadith_uid"],
                "source_hadith_book_id": row["hadith_book_id"],
                "source_hadith_chapter_id": row["hadith_chapter_id"],
                "source_chapter_name_en": row["chapter_name_en"],
                "source_narrator_en": row["narrator_en"],
                "verification": {
                    "arabic_match_method": match["status"],
                    "arabic_match_metrics": match["metrics"],
                    "arabic_match_margin": match["margin"],
                    "source_arabic_sha256": sha(match_identity(row["arabic"]).encode("utf-8")),
                    "core_arabic_sha256": sha(match_identity(core[number]).encode("utf-8")),
                    "translation_sha256": sha(row["text"].encode("utf-8")),
                    "source_narrator_sha256": sha(row["narrator_en"].encode("utf-8")),
                },
            })
        collection_rows = []
        for number, items in sorted(proposals.items(), key=lambda pair: int(pair[0])):
            # Distinct source rows colliding even with identical English may
            # indicate a split/merge; do not collapse them silently.
            if len(items) != 1:
                counts["collision_records_rejected"] += 1
                counts["collision_source_rows_rejected"] += len(items)
                continue
            collection_rows.append(items[0])
        counts["accepted_rows"] = len(collection_rows)
        stats[collection] = dict(sorted(counts.items()))
        accepted.extend(collection_rows)
    return accepted, stats, files


def write_snapshot(out, accepted, stats, core_files, core_inventory, readme, diagnostics, samples):
    """Validate a sibling staging directory before replacing an old snapshot."""
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{out.name}-staging-", dir=out.parent) as temporary:
        staging = Path(temporary) / "snapshot"
        staging.mkdir()
        translations = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in accepted).encode("utf-8")
        diagnostic_bytes = (json.dumps({"counts": diagnostics, "raw_field_samples": samples}, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        (staging / "translations.jsonl").write_bytes(translations)
        (staging / "DATASET_CARD.md").write_bytes(readme)
        (staging / "source-diagnostics.json").write_bytes(diagnostic_bytes)
        manifest = {
            "schema": 1, "provider": DATASET, "provider_revision": REVISION,
            "captured_on": "2026-09-27", "languages": ["ar", "en"],
            "collections": {cid: sum(row["collection"] == cid for row in accepted) for cid in diagnostics},
            "runtime_network_required": False, "normal_build_network_required": False,
            "source_url": DATA_URL, "source_file_sha256": EXPECTED_DATA_SHA256,
            "source_file_bytes": EXPECTED_DATA_BYTES, "dataset_card_url": README_URL,
            "dataset_card_sha256": sha(readme), "source_diagnostics_sha256": sha(diagnostic_bytes),
            "license_declaration": "MIT (dataset card)",
            "license_note": "The dataset publisher's declaration is retained; this is not an independent rights determination for every underlying translation.",
            "translation_record_count": len(accepted), "translations_sha256": sha(translations),
            "source_diagnostics": diagnostics, "stats": stats,
            "core_upstream_commit": core_inventory["upstream_commit"],
            "core_source_sha256": EXPECTED_CORE_SOURCE_SHA256, "core_files": core_files,
            "verification_policy": (
                "Source Arabic and unchanged English body come from one pinned dataset row. "
                "Full normalized Arabic equality must identify exactly one core record. Otherwise "
                "lexical identity permits differences only in complete known honorific formulas, "
                "with all remaining narration tokens equal. It additionally requires at least 92% "
                "ordered and multiset token coverage in both directions, 80% five-gram coverage "
                "in both directions, a 12-token contiguous span, and a score margin of at least "
                "0.055 over plausible alternatives. Proper substring matches, ambiguous identities, "
                "number-only links, collisions, weak and split/merge mappings are rejected. These "
                "checks do not assert religious authenticity or independently certify translation quality."
            ),
            "limitations": [
                "All 3406 selected Darimi rows have empty English; this source adds zero Darimi translations.",
                "English availability in the dataset card is not a row-level completeness guarantee.",
                "This partial fallback never overwrites an existing higher-priority English translation.",
            ],
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (staging / "README.md").write_text(
            "# Ahmad/Darimi English local snapshot\n\n"
            "Pinned source: gurgutan/sunnah_ar_en_dataset at `" + REVISION + "`. "
            "The original dataset card is retained unchanged. Its MIT declaration is attributed "
            "to the dataset publisher; it is not an independent statement about every underlying translation.\n\n"
            "The source has 1,374 Ahmad rows (1,359 bilingual) and 3,406 Darimi rows "
            "(**all English fields empty**). Darimi routing works; missing source English caused "
            "the earlier zero. `source-diagnostics.json` preserves counts and actual field repr/type samples.\n\n"
            f"Accepted full-record Arabic mappings: Ahmad **{manifest['collections']['ahmad']}**, "
            f"Darimi **{manifest['collections']['darimi']}**. This is partial coverage. "
            "Matching indicates textual correspondence, not authenticity grading. "
            "Source Arabic, original English body, narrator (separate), source UID and revision are "
            "stored with every accepted row, so offline build verification does not depend on a website.\n\n"
            "Normal builds read only these files and the pinned local Arabic core. They never run "
            "the acquisition script. Reproduce maintainer acquisition from verified cached originals:\n\n"
            "```sh\npython tools/acquire_gurgutan_ahmad_darimi.py \\\n"
            "  --dataset-file /path/to/sunnah_ar_en_dataset.jsonl.gz \\\n"
            "  --dataset-card-file /path/to/DATASET_CARD.md\n```\n\n"
            "Both cached inputs are SHA-256 checked before use. Omit both file options only for "
            "explicit maintainer network acquisition. Source bytes, card, diagnostics, accepted "
            "translations and local core inputs are locked in `manifest.json`.\n",
            encoding="utf-8",
        )
        loaded = [json.loads(line) for line in (staging / "translations.jsonl").read_text(encoding="utf-8").splitlines()]
        if len(loaded) != manifest["translation_record_count"] or sha((staging / "translations.jsonl").read_bytes()) != manifest["translations_sha256"]:
            raise ValueError("Snapshot failed staged read-back verification")
        backup = Path(temporary) / "previous"
        if out.exists():
            out.rename(backup)
        try:
            staging.rename(out)
        except BaseException:
            if backup.exists():
                backup.rename(out)
            raise
        return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--dataset-file", type=Path)
    parser.add_argument("--dataset-card-file", type=Path)
    args = parser.parse_args()
    if bool(args.dataset_file) != bool(args.dataset_card_file):
        parser.error("Supply both cached file options for an entirely offline acquisition")
    raw = args.dataset_file.read_bytes() if args.dataset_file else fetch(DATA_URL)
    if len(raw) != EXPECTED_DATA_BYTES or sha(raw) != EXPECTED_DATA_SHA256:
        raise ValueError(f"Pinned dataset bytes changed: bytes={len(raw)} sha256={sha(raw)}")
    readme = args.dataset_card_file.read_bytes() if args.dataset_card_file else fetch(README_URL)
    if sha(readme) != EXPECTED_CARD_SHA256:
        raise ValueError("Pinned dataset card checksum changed")
    if sha((CORE / "SOURCE.json").read_bytes()) != EXPECTED_CORE_SOURCE_SHA256:
        raise ValueError("Pinned local Arabic inventory changed")
    inventory = json.loads((CORE / "SOURCE.json").read_text(encoding="utf-8"))
    source_rows, diagnostics, samples = select_source_rows(raw)
    if diagnostics != EXPECTED_DIAGNOSTICS:
        raise ValueError("Pinned source row diagnostics changed: " + json.dumps(diagnostics))
    print(json.dumps({"source_diagnostics": diagnostics}), flush=True)
    accepted, stats, files = acquire_rows(source_rows, inventory)
    actual = {cid: sum(row["collection"] == cid for row in accepted) for cid in EXPECTED_ACCEPTED}
    if actual != EXPECTED_ACCEPTED:
        raise ValueError("Pinned accepted coverage changed; keeping existing output untouched: " + json.dumps(actual))
    manifest = write_snapshot(args.output, accepted, stats, files, inventory, readme, diagnostics, samples)
    print(json.dumps({"collections": manifest["collections"], "stats": stats, "translations_sha256": manifest["translations_sha256"]}, indent=2))


if __name__ == "__main__":
    main()
