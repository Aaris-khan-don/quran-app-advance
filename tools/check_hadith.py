#!/usr/bin/env python3
"""Offline end-to-end verifier for the bundled Aaris Hadith evidence pack.

The check independently verifies the pinned vocalized core-nine source, the checked-in official
HadeethEnc Arabic/English/Urdu/Hindi snapshots, the normalized source pack and final SQLite.
No network, API key, Android SDK or APK build is required.
"""
import argparse
import csv
import gzip
import hashlib
import json
import re
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

from prepare_open_hadith_data import (
    display_text, plain_identity, plain_records, source_paths, vocalized_records
)
from build_hadith import normalize_arabic, search_text
from hadeethenc_xlsx import parse_workbook, source_identity
from hadeethenc_core_links import (
    exact_word_span, load_reference_crosswalk, match_identity, match_tokens,
    official_collection_hints,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "source-vault" / "hadith" / "open-hadith-data"
HADEETHENC = ROOT / "source-vault" / "hadith" / "hadeethenc" / "current"
SUNNAH_SAMPLE = ROOT / "source-vault" / "hadith" / "sunnah-official-sample" / "bukhari-en"
ISLAMHOUSE_MUSLIM = ROOT / "source-vault" / "hadith" / "islamhouse" / "muslim-en"
ISLAMHOUSE_BRIGHT_PEARLS = ROOT / "source-vault" / "hadith" / "islamhouse" / "bright-pearls-en"
CTAN_HADITH = ROOT / "source-vault" / "hadith" / "ctan-hadith" / "en-core"
CORE_IDS = [
    "bukhari", "muslim", "nasai", "abudawud", "tirmidhi",
    "ibnmajah", "malik", "ahmad", "darimi",
]


def check_rejections(scratch):
    """Swapped narrations and dropped marks must not be accepted as a source update."""
    path = scratch / "fixture.csv.gz"
    baseline = {"1": "إنما الأعمال بالنيات"}
    correct = "\u200f إِنَّمَا  الْأَعْمَالُ بِالنِّيَّاتِ \u200f"

    def write(rows):
        with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)

    write([["1", correct, "Commentary is not the narration or a translation"]])
    assert list(vocalized_records(path, 3, baseline)) == [("1", display_text(correct))]
    for rows in [
        [["1", "إنما الأعمال بالنيات", ""]],
        [["2", correct, ""]],
        [["1", "إِنَّمَا الْأَعْمَالُ بِالأَقْوَالِ", ""]],
        [["1", correct, ""], ["1", correct, ""]],
        [],
    ]:
        write(rows)
        try:
            list(vocalized_records(path, 3, baseline))
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted an invalid vocalized source fixture")


def checked_hadeethenc():
    manifest = json.loads((HADEETHENC / "manifest.json").read_text(encoding="utf-8"))
    declared = {item["language"]: item for item in manifest["languages"]}
    assert set(declared) == {"ar", "en", "ur", "hi"}
    parsed = {}
    for language in ("ar", "en", "ur", "hi"):
        path = HADEETHENC / f"{language}.xlsx"
        meta = declared[language]
        assert path.stat().st_size == int(meta["bytes"])
        assert hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"]
        parsed[language] = parse_workbook(path, language)
        if parsed[language]["version"]:
            assert parsed[language]["version"] == str(meta["version"])

    canonical = parsed["ar"]["records"]
    withheld = {}
    for language in ("en", "ur", "hi"):
        records = parsed[language]["records"]
        assert set(records) <= set(canonical)
        withheld[language] = [
            hid for hid, row in records.items()
            if source_identity(row["arabic"]) != source_identity(canonical[hid]["arabic"])
        ]
    return manifest, parsed, withheld


def checked_sunnah_sample():
    manifest_path = SUNNAH_SAMPLE / "manifest.json"
    records_path = SUNNAH_SAMPLE / "translations.jsonl"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema"] == 1
    assert manifest["provider"] == "Sunnah.com official API repository sample database"
    assert manifest["collection"] == "bukhari"
    assert manifest["language"] == "en"
    assert manifest["runtime_network_required"] is False
    assert manifest["normal_build_network_required"] is False
    assert re.fullmatch(r"[0-9a-f]{40}", manifest["source_commit"])
    assert hashlib.sha256(records_path.read_bytes()).hexdigest() == manifest["translations_sha256"]

    records = {}
    for line_no, raw in enumerate(records_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        number = str(row["core_record_number"])
        assert row["collection"] == "bukhari" and row["language"] == "en"
        assert re.fullmatch(r"\d+", number) and number not in records
        assert hashlib.sha256(row["text"].encode("utf-8")).hexdigest() == (
            row["verification"]["translation_sha256"]
        )
        assert isinstance(row["arabic_urn"], int) and isinstance(row["english_urn"], int)
        records[number] = row
    assert len(records) == int(manifest["translation_record_count"]) == 552
    return manifest, records


def checked_islamhouse_muslim():
    manifest_path = ISLAMHOUSE_MUSLIM / "manifest.json"
    records_path = ISLAMHOUSE_MUSLIM / "translations.jsonl"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema"] == 1
    assert manifest["provider"] == "IslamHouse.com"
    assert manifest["collection"] == "muslim"
    assert manifest["language"] == "en"
    assert manifest["translator"] == "AbdulHamid Siddiqui"
    assert manifest["runtime_network_required"] is False
    assert manifest["normal_build_network_required"] is False
    assert re.fullmatch(r"[0-9a-f]{40}", manifest["source_policy_commit"])
    assert re.fullmatch(r"[0-9a-f]{40}", manifest["bridge_commit"])
    assert hashlib.sha256(records_path.read_bytes()).hexdigest() == manifest["translations_sha256"]

    records = {}
    for line_no, raw in enumerate(records_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        number = str(row["core_record_number"])
        assert row["collection"] == "muslim"
        assert row["language"] == "en"
        assert row["translator"] == "AbdulHamid Siddiqui"
        assert re.fullmatch(r"\d+", number) and number not in records
        assert hashlib.sha256(row["text"].encode("utf-8")).hexdigest() == (
            row["verification"]["translation_sha256"]
        )
        assert re.fullmatch(r"[0-9a-f]{64}", row["verification"]["core_arabic_sha256"])
        assert isinstance(row["source_record"]["book"], int)
        assert isinstance(row["source_record"]["number"], int)
        records[number] = row
    assert len(records) == int(manifest["translation_record_count"]) == 3666
    return manifest, records


def checked_ctan_hadith():
    manifest_path = CTAN_HADITH / "manifest.json"
    records_path = CTAN_HADITH / "translations.jsonl"
    license_path = CTAN_HADITH / "LICENSE-EVIDENCE.md"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_counts = {"abudawud": 4152, "tirmidhi": 3643}
    assert manifest["schema"] == 1
    assert manifest["provider"] == "CTAN hadith package"
    assert manifest["package"] == "hadith"
    assert manifest["package_version"] == "1.1.0"
    assert manifest["runtime_network_required"] is False
    assert manifest["normal_build_network_required"] is False
    assert manifest["collections"] == expected_counts
    assert manifest["license_declaration"] == (
        "Hadith text data (.def files): Public domain (source: The Unlicense)"
    )
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_archive_sha256"])
    assert hashlib.sha256(records_path.read_bytes()).hexdigest() == manifest["translations_sha256"]
    license_text = license_path.read_text(encoding="utf-8")
    assert "Public Domain" in license_text and "Unlicense" in license_text

    records = {}
    counts = {cid: 0 for cid in expected_counts}
    for line_no, raw in enumerate(records_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        cid = row["collection"]
        number = str(row["core_record_number"])
        assert cid in counts
        assert row["language"] == "en"
        assert re.fullmatch(r"\d+", number)
        assert (cid, number) not in records
        assert str(row["source_record_number"]).strip()
        assert hashlib.sha256(row["text"].encode("utf-8")).hexdigest() == (
            row["verification"]["translation_sha256"]
        )
        assert re.fullmatch(r"[0-9a-f]{64}", row["verification"]["core_arabic_sha256"])
        records[(cid, number)] = row
        counts[cid] += 1
    assert len(records) == int(manifest["translation_record_count"]) == 7795
    assert counts == expected_counts
    return manifest, records


def checked_islamhouse_bright_pearls():
    manifest_path = ISLAMHOUSE_BRIGHT_PEARLS / "manifest.json"
    records_path = ISLAMHOUSE_BRIGHT_PEARLS / "translations.jsonl"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema"] == 1
    assert manifest["provider"] == "IslamHouse.com"
    assert manifest["title"] == "The Bright Pearls that the Compilers of the Six Books Agreed Upon"
    assert manifest["runtime_network_required"] is False
    assert manifest["normal_build_network_required"] is False
    assert re.fullmatch(r"[0-9a-f]{40}", manifest["source_policy_commit"])
    assert re.fullmatch(r"[0-9a-f]{40}", manifest["bridge_commit"])
    assert hashlib.sha256(records_path.read_bytes()).hexdigest() == manifest["translations_sha256"]
    assert manifest["collection_record_counts"] == {"abudawud": 209, "tirmidhi": 245}

    records = {}
    counts = {"abudawud": 0, "tirmidhi": 0}
    for line_no, raw in enumerate(records_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        cid = row["collection"]
        number = str(row["core_record_number"])
        assert cid in counts
        assert row["language"] == "en"
        assert row["rendering_scope"] == "six-books-parallel-bukhari-wording"
        assert re.fullmatch(r"\d+", number)
        assert (cid, number) not in records
        assert isinstance(row["source_reference_number"], int)
        assert hashlib.sha256(row["text"].encode("utf-8")).hexdigest() == (
            row["verification"]["translation_sha256"]
        )
        assert re.fullmatch(r"[0-9a-f]{64}", row["verification"]["core_arabic_sha256"])
        records[(cid, number)] = row
        counts[cid] += 1
    assert len(records) == int(manifest["translation_record_count"]) == 454
    assert counts == manifest["collection_record_counts"]
    return manifest, records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    args = parser.parse_args()

    # Lifecycle regression: a selected Hadith can live on a later search page. After Activity
    # recreation only the first search page is reloaded, so PDF/compare must resolve saved IDs from
    # the immutable local pack instead of silently dropping selections that are not in hadithHits.
    main_activity_text = (ROOT / "app/src/main/java/com/aaris/quran/MainActivity.java").read_text(encoding="utf-8")
    hadith_store_text = (ROOT / "app/src/main/java/com/aaris/quran/HadithStore.java").read_text(encoding="utf-8")
    research_export_text = (ROOT / "app/src/main/java/com/aaris/quran/ResearchExport.java").read_text(encoding="utf-8")
    assert "List<Record> records(Collection<String> ids)" in hadith_store_text
    assert "for(int start=0;start<all.size();start+=400)" in hadith_store_text, "Saved Hadith ID resolution must stay below SQLite bind limits"
    assert "static Hit selected(Record record)" in hadith_store_text and "selectionOnly" in hadith_store_text
    assert "private void resolveHadithResearchSelection(List<HadithStore.Hit> loaded)" in main_activity_text
    resolver_start = main_activity_text.index("    private void resolveHadithResearchSelection(")
    resolver_end = main_activity_text.index("\n    private void shareResearch(boolean hadith)", resolver_start)
    resolver = main_activity_text[resolver_start:resolver_end]
    assert "hadithBrowseWorker.submit" in resolver and "store.records(missing)" in resolver, "Off-page selected Hadith resolution must stay off the Android UI thread"
    assert "HadithStore.Hit.selected(record)" in resolver, "Restored selections need a neutral source-only evidence state"
    assert "if(!selectedHadith.isEmpty()&&hits.size()<selectedHadith.size())" in main_activity_text
    assert "ResearchExport.hadithRetrievalLabel(hit)" in main_activity_text
    assert "Selected source records for comparison. Search-match details are shown only where still available" in main_activity_text, "Restored Hadith comparison must not describe source-only selections as fresh search matches"
    assert "if(hit.selectionOnly)return \"SELECTED SOURCE" in research_export_text, "Restored selection exports must not fabricate search-match confidence"

    source = args.source.resolve()
    inventory = json.loads((source / "SOURCE.json").read_text(encoding="utf-8"))
    expected_core = {
        collection_id: int(meta["expected_record_count"])
        for collection_id, meta in inventory["collections"].items()
    }
    if list(expected_core) != CORE_IDS:
        raise SystemExit("Unexpected core-nine collection inventory/order")
    core_total = sum(expected_core.values())
    if core_total != 62169:
        raise SystemExit(f"Unexpected pinned record total: {core_total}")

    hadeethenc_manifest, hadeethenc, he_withheld = checked_hadeethenc()
    sunnah_sample_manifest, sunnah_sample_records = checked_sunnah_sample()
    islamhouse_muslim_manifest, islamhouse_muslim_records = checked_islamhouse_muslim()
    ctan_manifest, ctan_records = checked_ctan_hadith()
    bright_manifest, bright_records = checked_islamhouse_bright_pearls()
    reference_crosswalk, reference_crosswalk_stats = load_reference_crosswalk()
    assert set(reference_crosswalk) <= set(hadeethenc["ar"]["records"])
    assert reference_crosswalk_stats["crosswalk_rows"] > 0
    he_count = len(hadeethenc["ar"]["records"])
    he_translation_counts = {
        language: len(hadeethenc[language]["records"]) - len(he_withheld[language])
        for language in ("en", "ur", "hi")
    }
    expected_all = dict(expected_core)
    expected_all["hadeethenc"] = he_count
    final_total = core_total + he_count

    with tempfile.TemporaryDirectory(prefix="aaris-hadith-check-") as scratch:
        scratch = Path(scratch)
        check_rejections(scratch)
        prepared = scratch / "prepared"
        sqlite_path = scratch / "hadith.sqlite"

        subprocess.run([
            sys.executable,
            str(ROOT / "tools" / "prepare_open_hadith_data.py"),
            "--source", str(source),
            "--output", str(prepared),
        ], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)

        prepared_manifest = json.loads((prepared / "manifest.json").read_text(encoding="utf-8"))
        counts = {k: int(v) for k, v in prepared_manifest["collection_record_counts"].items()}
        assert counts == expected_all, (counts, expected_all)
        assert prepared_manifest["runtime_network_required"] is False
        assert set(prepared_manifest["language_coverage"]) == {"ar", "en", "hi", "ur"}
        assert prepared_manifest["vocalization"]["generated"] is False
        assert prepared_manifest["vocalization"]["records_with_vowel_marks"] == core_total
        assert prepared_manifest["required_collection_ids"] == CORE_IDS + ["hadeethenc"]
        assert prepared_manifest["require_vowel_marks_collection_ids"] == CORE_IDS
        assert prepared_manifest["hadeethenc_translation_record_counts"] == he_translation_counts
        core_link_counts = prepared_manifest["core_linked_translation_record_counts"]
        assert set(core_link_counts) == set(CORE_IDS)
        assert all(set(values) == {"en", "ur", "hi"} for values in core_link_counts.values())
        core_link_total = sum(sum(int(v) for v in values.values()) for values in core_link_counts.values())
        sample_source_count = int(prepared_manifest["sunnah_official_sample_translation_record_count"])
        sample_fallback_count = int(prepared_manifest["sunnah_official_sample_fallback_installed"])
        sample_overlap_count = int(prepared_manifest["sunnah_official_sample_overlap_with_hadeethenc"])
        sample_source = prepared_manifest["sunnah_official_sample_source"]
        assert sample_source_count == len(sunnah_sample_records) == 552
        assert sample_fallback_count > 0
        assert sample_fallback_count + sample_overlap_count <= sample_source_count
        assert sample_source["provider"] == sunnah_sample_manifest["provider"]
        assert sample_source["source_commit"] == sunnah_sample_manifest["source_commit"]
        assert sample_source["source_sha256"] == sunnah_sample_manifest["source_sha256"]
        assert sample_source["translations_sha256"] == sunnah_sample_manifest["translations_sha256"]

        muslim_source_count = int(prepared_manifest["islamhouse_muslim_translation_record_count"])
        muslim_fallback_count = int(prepared_manifest["islamhouse_muslim_fallback_installed"])
        muslim_overlap_count = int(prepared_manifest["islamhouse_muslim_overlap_with_hadeethenc"])
        muslim_source = prepared_manifest["islamhouse_muslim_source"]
        assert muslim_source_count == len(islamhouse_muslim_records) == 3666
        assert muslim_fallback_count > 0
        assert muslim_fallback_count + muslim_overlap_count <= muslim_source_count
        assert muslim_source["provider"] == islamhouse_muslim_manifest["provider"]
        assert muslim_source["translator"] == islamhouse_muslim_manifest["translator"]
        assert muslim_source["source_download_sha256"] == islamhouse_muslim_manifest["source_download_sha256"]
        assert muslim_source["source_policy_commit"] == islamhouse_muslim_manifest["source_policy_commit"]
        assert muslim_source["bridge_commit"] == islamhouse_muslim_manifest["bridge_commit"]
        assert muslim_source["bridge_english_sha256"] == islamhouse_muslim_manifest["bridge_english_sha256"]
        assert muslim_source["bridge_arabic_sha256"] == islamhouse_muslim_manifest["bridge_arabic_sha256"]
        assert muslim_source["translations_sha256"] == islamhouse_muslim_manifest["translations_sha256"]

        ctan_source_count = int(prepared_manifest["ctan_hadith_translation_record_count"])
        ctan_collection_counts = prepared_manifest["ctan_hadith_collection_record_counts"]
        ctan_fallback_counts = prepared_manifest["ctan_hadith_fallback_installed"]
        ctan_overlap_counts = prepared_manifest["ctan_hadith_overlap_with_existing_english"]
        ctan_source = prepared_manifest["ctan_hadith_source"]
        assert ctan_source_count == len(ctan_records) == 7795
        assert ctan_collection_counts == {"abudawud": 4152, "tirmidhi": 3643}
        assert set(ctan_fallback_counts) == {"abudawud", "tirmidhi"}
        assert set(ctan_overlap_counts) == {"abudawud", "tirmidhi"}
        for cid in ("abudawud", "tirmidhi"):
            assert int(ctan_fallback_counts[cid]) >= 0
            assert int(ctan_overlap_counts[cid]) >= 0
            assert (
                int(ctan_fallback_counts[cid]) + int(ctan_overlap_counts[cid])
                == int(ctan_collection_counts[cid])
            )
        assert sum(int(v) for v in ctan_fallback_counts.values()) > 0
        assert ctan_source["provider"] == ctan_manifest["provider"]
        assert ctan_source["package_version"] == ctan_manifest["package_version"]
        assert ctan_source["source_archive_sha256"] == ctan_manifest["source_archive_sha256"]
        assert ctan_source["translations_sha256"] == ctan_manifest["translations_sha256"]
        assert ctan_source["license_declaration"] == ctan_manifest["license_declaration"]

        bright_source_count = int(
            prepared_manifest["islamhouse_bright_pearls_translation_record_count"]
        )
        bright_collection_counts = prepared_manifest[
            "islamhouse_bright_pearls_collection_record_counts"
        ]
        bright_fallback_counts = prepared_manifest[
            "islamhouse_bright_pearls_fallback_installed"
        ]
        bright_overlap_counts = prepared_manifest[
            "islamhouse_bright_pearls_overlap_with_existing_english"
        ]
        bright_source = prepared_manifest["islamhouse_bright_pearls_source"]
        assert bright_source_count == len(bright_records) == 454
        assert bright_collection_counts == {"abudawud": 209, "tirmidhi": 245}
        assert set(bright_fallback_counts) == {"abudawud", "tirmidhi"}
        assert set(bright_overlap_counts) == {"abudawud", "tirmidhi"}
        for cid in ("abudawud", "tirmidhi"):
            assert int(bright_fallback_counts[cid]) >= 0
            assert (
                int(bright_fallback_counts[cid]) + int(bright_overlap_counts[cid])
                == int(bright_collection_counts[cid])
            )
        assert sum(int(v) for v in bright_fallback_counts.values()) >= 0
        assert sum(int(v) for v in bright_overlap_counts.values()) >= 0
        assert bright_source["provider"] == bright_manifest["provider"]
        assert bright_source["title"] == bright_manifest["title"]
        assert bright_source["source_download_sha256"] == bright_manifest["source_download_sha256"]
        assert bright_source["source_policy_commit"] == bright_manifest["source_policy_commit"]
        assert bright_source["bridge_commit"] == bright_manifest["bridge_commit"]
        assert bright_source["translations_sha256"] == bright_manifest["translations_sha256"]
        assert bright_source["rendering_scope"] == "six-books-parallel-bukhari-wording"

        link_stats = prepared_manifest["hadeethenc_core_link_stats"]
        assert int(link_stats["candidate_hadeethenc_rows"]) > 0
        assert int(link_stats["linked_core_records"]) > 0
        assert "cross-edition Arabic" not in link_stats["match_policy"] or "Reference numbers" in link_stats["match_policy"]
        assert "provenance only" in link_stats["match_policy"]
        assert int(link_stats["all_translated_hadeethenc_rows"]) >= int(link_stats["candidate_hadeethenc_rows"])
        assert int(link_stats["translated_rows_without_reference_crosswalk"]) >= 0
        assert int(link_stats["global_resolved_core_records"]) >= 0
        assert int(link_stats["official_takhrij_hint_rows"]) > 0
        assert int(link_stats["official_takhrij_hint_only_rows"]) > 0
        assert set(link_stats["official_takhrij_collection_candidate_counts"]) == set(CORE_IDS)
        assert set(link_stats["global_exact"]) == set(CORE_IDS)
        assert set(link_stats["global_near_exact"]) == set(CORE_IDS)
        assert set(link_stats["global_collisions"]) == set(CORE_IDS)
        assert int(link_stats["repeat_resolved_core_records"]) >= 0
        assert set(link_stats["repeat_exact"]) == set(CORE_IDS)
        assert set(link_stats["repeat_collisions"]) == set(CORE_IDS)
        assert set(link_stats["repeat_existing_skipped"]) == set(CORE_IDS)
        assert set(link_stats["repeat_short_source_rejected"]) == set(CORE_IDS)
        assert set(link_stats["repeat_source_rows"]) == set(CORE_IDS)
        context_counts = prepared_manifest["hadeethenc_search_context_counts"]
        assert set(context_counts) == {"ar","en","ur","hi"} and all(int(v)>0 for v in context_counts.values())
        assert prepared_manifest["hadeethenc_withheld_translation_ids"] == he_withheld

        subprocess.run([
            sys.executable,
            str(ROOT / "tools" / "build_hadith.py"),
            "--source", str(prepared),
            "--output", str(sqlite_path),
        ], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)

        generated = json.loads((sqlite_path.parent / "hadith-manifest.json").read_text(encoding="utf-8"))
        assert generated["schema_version"] == 2
        assert generated["collections"] == 10
        assert generated["records"] == final_total
        assert set(generated["language_coverage"]) == {"ar", "en", "hi", "ur"}
        assert generated["runtime_network_required"] is False
        assert generated["vocalized_required_collection_ids"] == CORE_IDS
        assert generated["arabic_records_with_vowel_marks"] >= core_total
        assert generated["vocalization"]["origin"] == "published-upstream"
        assert generated["editorial_translations"] == (
            sum(he_translation_counts.values()) + core_link_total
            + sample_fallback_count + muslim_fallback_count
            + sum(int(v) for v in ctan_fallback_counts.values())
            + sum(int(v) for v in bright_fallback_counts.values())
        )
        assert generated["search_contexts"] == sum(int(v) for v in context_counts.values())
        assert generated["hadeethenc_translation_record_counts"] == he_translation_counts
        assert generated["hadeethenc_withheld_translation_ids"] == he_withheld
        assert generated["core_linked_translation_record_counts"] == core_link_counts
        assert generated["sunnah_official_sample_translation_record_count"] == sample_source_count
        assert generated["sunnah_official_sample_fallback_installed"] == sample_fallback_count
        assert generated["sunnah_official_sample_overlap_with_hadeethenc"] == sample_overlap_count
        assert generated["sunnah_official_sample_source"] == sample_source
        assert generated["islamhouse_muslim_translation_record_count"] == muslim_source_count
        assert generated["islamhouse_muslim_fallback_installed"] == muslim_fallback_count
        assert generated["islamhouse_muslim_overlap_with_hadeethenc"] == muslim_overlap_count
        assert generated["islamhouse_muslim_source"] == muslim_source
        assert generated["ctan_hadith_translation_record_count"] == ctan_source_count
        assert generated["ctan_hadith_collection_record_counts"] == ctan_collection_counts
        assert generated["ctan_hadith_fallback_installed"] == ctan_fallback_counts
        assert generated["ctan_hadith_overlap_with_existing_english"] == ctan_overlap_counts
        assert generated["ctan_hadith_source"] == ctan_source
        assert generated["islamhouse_bright_pearls_translation_record_count"] == bright_source_count
        assert generated["islamhouse_bright_pearls_collection_record_counts"] == bright_collection_counts
        assert generated["islamhouse_bright_pearls_fallback_installed"] == bright_fallback_counts
        assert generated["islamhouse_bright_pearls_overlap_with_existing_english"] == bright_overlap_counts
        assert generated["islamhouse_bright_pearls_source"] == bright_source
        assert generated["hadeethenc_core_link_stats"] == link_stats
        assert hashlib.sha256(sqlite_path.read_bytes()).hexdigest() == generated["sqlite_sha256"]
        assert sqlite_path.stat().st_size == int(generated["sqlite_bytes"]) and int(generated["sqlite_bytes"]) > 0

        db = sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)
        try:
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert db.execute("PRAGMA user_version").fetchone()[0] == 2
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            assert db.execute("SELECT count(*) FROM collection").fetchone()[0] == 10
            assert db.execute("SELECT count(*) FROM hadith").fetchone()[0] == final_total
            assert db.execute("SELECT count(*) FROM hadith_fts").fetchone()[0] == final_total
            assert db.execute("SELECT count(*) FROM editorial_translation").fetchone()[0] == (
                sum(he_translation_counts.values()) + core_link_total
                + sample_fallback_count + muslim_fallback_count
                + sum(int(v) for v in ctan_fallback_counts.values())
                + sum(int(v) for v in bright_fallback_counts.values())
            )
            assert db.execute("SELECT count(*) FROM search_context").fetchone()[0] == sum(int(v) for v in context_counts.values())
            assert db.execute("SELECT count(*) FROM search_token WHERE token='aarisfieldboundaryx'").fetchone()[0] == 0
            assert db.execute("SELECT count(*) FROM search_vocabulary WHERE token='aarisfieldboundaryx'").fetchone()[0] == 0
            assert db.execute("SELECT count(*) FROM search_context WHERE language='hi' AND trim(roman)<>''").fetchone()[0] > 0

            actual = dict(db.execute(
                "SELECT collection_id,COUNT(*) FROM hadith GROUP BY collection_id ORDER BY collection_id"
            ))
            assert actual == expected_all, (actual, expected_all)

            for language, count in he_translation_counts.items():
                installed = db.execute(
                    "SELECT count(DISTINCT t.hadith_id) "
                    "FROM editorial_translation t JOIN hadith h ON h.id=t.hadith_id "
                    "WHERE h.collection_id='hadeethenc' AND t.language=? "
                    "AND t.status IN ('reviewed','released')", (language,)
                ).fetchone()[0]
                assert installed == count, (language, installed, count)

            # Core-nine translations are allowed only through the strict HadeethEnc link gate.
            installed_core_links = db.execute(
                "SELECT h.id,h.collection_id,h.record_number,h.arabic,t.id,t.language,t.text,t.source_ref "
                "FROM editorial_translation t JOIN hadith h ON h.id=t.hadith_id "
                "WHERE h.collection_id<>'hadeethenc' ORDER BY h.collection_id,h.record_number,t.language"
            ).fetchall()
            assert len(installed_core_links) == (
                core_link_total + sample_fallback_count + muslim_fallback_count
                + sum(int(v) for v in ctan_fallback_counts.values())
                + sum(int(v) for v in bright_fallback_counts.values())
            )
            actual_core_counts = {
                collection_id: {"en": 0, "ur": 0, "hi": 0} for collection_id in CORE_IDS
            }
            sample_installed_seen = 0
            muslim_installed_seen = 0
            ctan_installed_seen = {"abudawud": 0, "tirmidhi": 0}
            bright_installed_seen = {"abudawud": 0, "tirmidhi": 0}
            for core_id, collection_id, number, core_arabic, translation_id, language, text, source_ref in installed_core_links:
                assert language in {"en", "ur", "hi"}

                sample_match = re.search(r":sunnahsample:(\d+):([0-9a-f]{12})$", translation_id)
                if sample_match:
                    assert collection_id == "bukhari" and language == "en"
                    assert number in sunnah_sample_records
                    sample = sunnah_sample_records[number]
                    assert sample_match.group(1) == str(sample["english_urn"])
                    assert sample_match.group(2) == sunnah_sample_manifest["source_commit"][:12]
                    assert text == sample["text"]
                    assert sample["verification"]["core_arabic_sha256"] == hashlib.sha256(
                        match_identity(core_arabic).encode("utf-8")
                    ).hexdigest()
                    assert sunnah_sample_manifest["source_commit"] in source_ref
                    assert f"English URN {sample['english_urn']}" in source_ref
                    assert f"paired Arabic URN {sample['arabic_urn']}" in source_ref
                    # Fallback means there must not be a second installed English translation
                    # (for example HadeethEnc) for the same local Hadith.
                    english_rows = db.execute(
                        "SELECT count(*) FROM editorial_translation "
                        "WHERE hadith_id=? AND language='en' AND status IN ('reviewed','released')",
                        (core_id,),
                    ).fetchone()[0]
                    assert english_rows == 1, ("Sunnah sample was not fallback-only", core_id)
                    sample_installed_seen += 1
                    continue

                muslim_match = re.search(
                    r":islamhouse-muslim:(\d+):(\d+):([0-9a-f]{12})$", translation_id
                )
                if muslim_match:
                    assert collection_id == "muslim" and language == "en"
                    assert number in islamhouse_muslim_records
                    sample = islamhouse_muslim_records[number]
                    assert muslim_match.group(1) == str(sample["source_record"]["book"])
                    assert muslim_match.group(2) == str(sample["source_record"]["number"])
                    assert muslim_match.group(3) == islamhouse_muslim_manifest["translations_sha256"][:12]
                    assert text == sample["text"]
                    assert sample["verification"]["core_arabic_sha256"] == hashlib.sha256(
                        match_identity(core_arabic).encode("utf-8")
                    ).hexdigest()
                    assert "IslamHouse.com · Sahih Muslim English" in source_ref
                    assert "translator AbdulHamid Siddiqui" in source_ref
                    assert islamhouse_muslim_manifest["source_page"] in source_ref
                    english_rows = db.execute(
                        "SELECT count(*) FROM editorial_translation "
                        "WHERE hadith_id=? AND language='en' AND status IN ('reviewed','released')",
                        (core_id,),
                    ).fetchone()[0]
                    assert english_rows == 1, ("IslamHouse Muslim was not fallback-only", core_id)
                    muslim_installed_seen += 1
                    continue

                ctan_match = re.search(
                    r":ctan-hadith:([^:]+):([0-9a-f]{12})$", translation_id
                )
                if ctan_match:
                    assert collection_id in {"abudawud", "tirmidhi"} and language == "en"
                    assert (collection_id, number) in ctan_records
                    sample = ctan_records[(collection_id, number)]
                    assert ctan_match.group(1) == str(sample["source_record_number"])
                    assert ctan_match.group(2) == ctan_manifest["translations_sha256"][:12]
                    assert text == sample["text"]
                    assert sample["verification"]["core_arabic_sha256"] == hashlib.sha256(
                        match_identity(core_arabic).encode("utf-8")
                    ).hexdigest()
                    assert "CTAN hadith package" in source_ref
                    assert "Public Domain (The Unlicense)" in source_ref
                    assert ctan_manifest["source_page"] in source_ref
                    english_rows = db.execute(
                        "SELECT count(*) FROM editorial_translation "
                        "WHERE hadith_id=? AND language='en' AND status IN ('reviewed','released')",
                        (core_id,),
                    ).fetchone()[0]
                    assert english_rows == 1, ("CTAN Hadith was not fallback-only", core_id)
                    ctan_installed_seen[collection_id] += 1
                    continue

                bright_match = re.search(
                    r":islamhouse-bright-pearls:(\d+):([0-9a-f]{12})$", translation_id
                )
                if bright_match:
                    assert collection_id in {"abudawud", "tirmidhi"} and language == "en"
                    assert (collection_id, number) in bright_records
                    sample = bright_records[(collection_id, number)]
                    assert bright_match.group(1) == str(sample["source_reference_number"])
                    assert bright_match.group(2) == bright_manifest["translations_sha256"][:12]
                    assert text == sample["text"]
                    assert sample["rendering_scope"] == "six-books-parallel-bukhari-wording"
                    assert sample["verification"]["core_arabic_sha256"] == hashlib.sha256(
                        match_identity(core_arabic).encode("utf-8")
                    ).hexdigest()
                    assert "parallel English rendering using al-Bukhari wording" in source_ref
                    assert bright_manifest["source_page"] in source_ref
                    english_rows = db.execute(
                        "SELECT count(*) FROM editorial_translation "
                        "WHERE hadith_id=? AND language='en' AND status IN ('reviewed','released')",
                        (core_id,),
                    ).fetchone()[0]
                    assert english_rows == 1, ("Bright Pearls was not fallback-only", core_id)
                    bright_installed_seen[collection_id] += 1
                    continue

                match = re.search(r":hadeethenc:(\d+):v", translation_id)
                assert match, ("Core translation has no recognized source identity", translation_id)
                he_id = match.group(1)
                assert he_id in hadeethenc["ar"]["records"]
                source_row = hadeethenc["ar"]["records"][he_id]
                source_tokens = match_tokens(source_row["arabic"])
                core_tokens = match_tokens(core_arabic)

                if "by officially-cited collection repeated exact Arabic matn identity" in source_ref:
                    proven_collections = {
                        cid for cid, _ in reference_crosswalk.get(he_id, [])
                    } | official_collection_hints(source_row.get("takhrij") or "")
                    assert collection_id in proven_collections, (
                        "Repeated translation is outside official HadeethEnc collection provenance",
                        collection_id, number, he_id,
                    )
                    assert len(source_tokens) >= 12, (
                        "Repeated translation source is too short for safe propagation",
                        collection_id, number, he_id, len(source_tokens),
                    )
                    source_norm = match_identity(source_row["arabic"])
                    core_norm = match_identity(core_arabic)
                    assert f" {source_norm} " in f" {core_norm} ", (
                        "Repeated translation lost complete contiguous Arabic matn identity",
                        collection_id, number, he_id,
                    )
                elif "cited-collection cross-edition Arabic" in source_ref:
                    if "official-takhrij cited-collection" in source_ref:
                        assert collection_id in official_collection_hints(
                            source_row.get("takhrij") or ""
                        ), (
                            "Core translation is outside the official HadeethEnc takhrij collection",
                            collection_id, number, he_id,
                        )
                    elif "reference-crosswalk cited-collection" in source_ref:
                        assert he_id in reference_crosswalk
                        assert any(cid == collection_id for cid, _ in reference_crosswalk[he_id]), (
                            "Core translation is outside the HadeethEnc crosswalk collection",
                            collection_id, number, he_id,
                        )
                    else:
                        raise AssertionError(("Unknown cited-collection provenance", source_ref))

                    source_grams = {
                        tuple(source_tokens[i:i + 5])
                        for i in range(max(0, len(source_tokens) - 4))
                    }
                    core_grams = {
                        tuple(core_tokens[i:i + 5])
                        for i in range(max(0, len(core_tokens) - 4))
                    }
                    assert len(source_grams & core_grams) >= 3, (
                        "Cited core translation lacks a strong Arabic lexical bridge",
                        collection_id, number, he_id,
                    )
                elif "by global Arabic exact identity match" in source_ref:
                    assert match_identity(source_row["arabic"]) == match_identity(core_arabic), (
                        "Global exact translation identity failed",
                        collection_id, number, he_id,
                    )
                elif "by global Arabic near-full exact span match" in source_ref:
                    assert len(source_tokens) >= 12 and len(core_tokens) >= 12
                    ratio = min(len(source_tokens), len(core_tokens)) / max(
                        len(source_tokens), len(core_tokens)
                    )
                    assert ratio >= 0.92, (
                        "Global near-full translation coverage fell below threshold",
                        collection_id, number, he_id, ratio,
                    )
                    assert exact_word_span(source_row["arabic"], core_arabic), (
                        "Global near-full translation lost exact contiguous Arabic identity",
                        collection_id, number, he_id,
                    )
                else:
                    raise AssertionError(("Unknown core translation link policy", source_ref))

                upstream = hadeethenc[language]["records"].get(he_id)
                assert upstream and he_id not in he_withheld[language]
                assert text == upstream["translation"]
                actual_core_counts[collection_id][language] += 1
            assert actual_core_counts == core_link_counts
            assert sample_installed_seen == sample_fallback_count
            assert muslim_installed_seen == muslim_fallback_count
            assert ctan_installed_seen == {
                cid: int(ctan_fallback_counts[cid]) for cid in ("abudawud", "tirmidhi")
            }
            assert bright_installed_seen == {
                cid: int(bright_fallback_counts[cid]) for cid in ("abudawud", "tirmidhi")
            }

            for collection_id, count in expected_core.items():
                first = db.execute(
                    "SELECT record_number FROM hadith WHERE collection_id=? "
                    "ORDER BY CAST(record_number AS INTEGER) LIMIT 1",
                    (collection_id,),
                ).fetchone()[0]
                last = db.execute(
                    "SELECT record_number FROM hadith WHERE collection_id=? "
                    "ORDER BY CAST(record_number AS INTEGER) DESC LIMIT 1",
                    (collection_id,),
                ).fetchone()[0]
                assert first == "1"
                assert last == str(count)

            for arabic, expected_hash in db.execute("SELECT arabic,source_sha256 FROM hadith"):
                assert hashlib.sha256(arabic.encode("utf-8")).hexdigest() == expected_hash

            # Independently compare every core-nine installed record with archived vocalized source.
            for cid, meta in inventory["collections"].items():
                plain = plain_records(source_paths(source, meta["local"]))
                installed = dict(db.execute(
                    "SELECT record_number,arabic FROM hadith WHERE collection_id=?", (cid,)
                ))
                checked = set()
                with gzip.open(source / meta["vocalized"]["local"], "rt",
                               encoding="utf-8-sig", newline="") as f:
                    for row in csv.reader(f, strict=True):
                        number = row[0].strip()
                        original = " ".join(row[1].replace("\u200f", "").split())
                        assert installed[number] == original, (cid, number, "source text changed")
                        assert plain_identity(installed[number]) == plain[number], (cid, number)
                        checked.add(number)
                assert checked == set(installed) == set(plain)
                edition = "open-hadith-data-" + inventory["upstream_commit"][:12]
                for hid, number in db.execute(
                    "SELECT id,record_number FROM hadith WHERE collection_id=?", (cid,)
                ):
                    assert hid == f"H:{cid}:{edition}:0:{number}", "Existing record identity changed"

            # HadeethEnc Arabic source identity and its three translations must survive unchanged.
            for hid, source_row in hadeethenc["ar"]["records"].items():
                installed = db.execute(
                    "SELECT arabic FROM hadith WHERE collection_id='hadeethenc' AND record_number=?",
                    (hid,),
                ).fetchone()
                assert installed and installed[0] == source_row["arabic"], ("HadeethEnc drift", hid)
                for language in ("en", "ur", "hi"):
                    upstream = hadeethenc[language]["records"].get(hid)
                    if not upstream:
                        continue
                    if hid in he_withheld[language]:
                        assert db.execute(
                            "SELECT count(*) FROM editorial_translation t JOIN hadith h ON h.id=t.hadith_id "
                            "WHERE h.collection_id='hadeethenc' AND h.record_number=? AND t.language=?",
                            (hid, language)
                        ).fetchone()[0] == 0, ("Withheld translation was installed", language, hid)
                        continue
                    translated = db.execute(
                        "SELECT text FROM editorial_translation t JOIN hadith h ON h.id=t.hadith_id "
                        "WHERE h.collection_id='hadeethenc' AND h.record_number=? AND t.language=? "
                        "AND t.status='released'", (hid, language)
                    ).fetchone()
                    assert translated and translated[0] == upstream["translation"], (
                        "HadeethEnc translation drift", language, hid
                    )

            # Arabic and multilingual translation terms are actually present in the local indexes.
            sample = db.execute(
                "SELECT arabic FROM hadith WHERE collection_id='bukhari' AND record_number='1'"
            ).fetchone()
            token = next((part for part in normalize_arabic(sample[0]).split() if len(part) >= 3), None)
            assert token and db.execute(
                "SELECT count(*) FROM hadith_fts WHERE hadith_fts MATCH ?", (f'"{token}"',)
            ).fetchone()[0] >= 1

            for language in ("en", "ur", "hi"):
                row = db.execute(
                    "SELECT t.hadith_id,t.text FROM editorial_translation t "
                    "WHERE t.language=? AND t.status='released' AND length(t.text)>20 LIMIT 1",
                    (language,)
                ).fetchone()
                assert row
                tokens = list(dict.fromkeys(search_text(row[1]).split()))
                assert tokens
                indexed = db.execute(
                    "SELECT count(*) FROM search_token st JOIN hadith h ON h.rowid=st.hadith_rowid "
                    "WHERE h.id=? AND st.token=?", (row[0], tokens[0])
                ).fetchone()[0]
                assert indexed == 1, ("Translation not indexed", language, row[0], tokens[0])
        finally:
            db.close()

    print(json.dumps({
        "status": "PASS",
        "collections": 10,
        "core_nine_records": core_total,
        "hadeethenc_records": he_count,
        "records": final_total,
        "hadeethenc_translation_records": he_translation_counts,
        "core_linked_translation_records": core_link_counts,
        "hadeethenc_core_link_stats": link_stats,
        "hadeethenc_withheld_translation_ids": he_withheld,
        "hadeethenc_versions": {
            item["language"]: item["version"] for item in hadeethenc_manifest["languages"]
        },
        "generated_diacritics": False,
        "language_coverage": ["ar", "en", "hi", "ur"],
        "runtime_network_required": False,
        "apk_built": False,
    }, indent=2))


if __name__ == "__main__":
    main()
