#!/usr/bin/env python3
"""Offline end-to-end verifier for the bundled Arabic-only Aaris Hadith pack."""
import argparse
import csv
import gzip
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from prepare_open_hadith_data import (
    display_text, plain_identity, plain_records, source_paths, vocalized_records
)
from hadeethenc_xlsx import parse_workbook

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "source-vault" / "hadith" / "open-hadith-data"
HADEETHENC = ROOT / "source-vault" / "hadith" / "hadeethenc" / "current"
CORE_IDS = [
    "bukhari", "muslim", "nasai", "abudawud", "tirmidhi",
    "ibnmajah", "malik", "ahmad", "darimi",
]
FORBIDDEN_TRANSLATION_PATHS = [
    ROOT / "source-vault/hadith/ctan-hadith",
    ROOT / "source-vault/hadith/gurgutan-sunnah-ar-en",
    ROOT / "source-vault/hadith/ibnmajah-completion",
    ROOT / "source-vault/hadith/islamhouse",
    ROOT / "source-vault/hadith/sunnah-official-sample",
    HADEETHENC / "en.xlsx",
    HADEETHENC / "ur.xlsx",
    HADEETHENC / "hi.xlsx",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_rejections(scratch: Path):
    path = scratch / "fixture.csv.gz"
    baseline = {"1": "إنما الأعمال بالنيات"}
    correct = "\u200f إِنَّمَا  الْأَعْمَالُ بِالنِّيَّاتِ \u200f"

    def write(rows):
        with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)

    write([["1", correct, "Arabic commentary only"]])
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
    languages = manifest.get("languages") or []
    assert manifest["schema"] == 1
    assert manifest["provider"] == "HadeethEnc.com"
    assert manifest["runtime_network_required"] is False
    assert len(languages) == 1 and languages[0]["language"] == "ar"
    meta = languages[0]
    path = HADEETHENC / "ar.xlsx"
    assert path.is_file()
    assert path.stat().st_size == int(meta["bytes"])
    assert sha256(path) == meta["sha256"]
    parsed = parse_workbook(path, "ar")
    if parsed["version"]:
        assert parsed["version"] == str(meta["version"])
    return manifest, parsed["records"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    args = parser.parse_args()
    source = args.source.resolve()

    for path in FORBIDDEN_TRANSLATION_PATHS:
        assert not path.exists(), f"Hadith translation payload still present: {path.relative_to(ROOT)}"

    inventory = json.loads((source / "SOURCE.json").read_text(encoding="utf-8"))
    expected_core = {
        collection_id: int(meta["expected_record_count"])
        for collection_id, meta in inventory["collections"].items()
    }
    assert list(expected_core) == CORE_IDS
    assert sum(expected_core.values()) == 62169

    core_records = {}
    for collection_id in CORE_IDS:
        meta = inventory["collections"][collection_id]
        baseline = plain_records(source_paths(source, meta["local"]))
        vocalized_path = source / meta["vocalized"]["local"]
        rows = dict(vocalized_records(vocalized_path, meta["vocalized"]["columns"], baseline))
        assert len(rows) == expected_core[collection_id]
        core_records[collection_id] = rows

    he_manifest, he_records = checked_hadeethenc()
    assert he_records
    expected_total = 62169 + len(he_records)

    with tempfile.TemporaryDirectory(prefix="aaris-hadith-arabic-") as tmp:
        tmp = Path(tmp)
        check_rejections(tmp)
        prepared = tmp / "source"
        db_path = tmp / "hadith.sqlite"

        subprocess.run([
            sys.executable, str(ROOT / "tools/prepare_open_hadith_data.py"),
            "--source", str(source), "--output", str(prepared)
        ], check=True, cwd=ROOT)
        prepared_manifest = json.loads((prepared / "manifest.json").read_text(encoding="utf-8"))
        assert prepared_manifest["pack_id"] == "aaris-offline-hadith-arabic"
        assert prepared_manifest["language_coverage"] == ["ar"]
        assert prepared_manifest["runtime_network_required"] is False
        assert prepared_manifest["normal_build_network_required"] is False
        assert prepared_manifest["required_collection_ids"] == CORE_IDS + ["hadeethenc"]
        assert set(prepared_manifest["collection_record_counts"]) == set(CORE_IDS + ["hadeethenc"])
        assert sum(int(v) for v in prepared_manifest["collection_record_counts"].values()) == expected_total
        serialized = json.dumps(prepared_manifest, ensure_ascii=False).lower()
        for forbidden in ("supplemental_english", "translation_record", "editorial_translation",
                          "search_context", "sunnah_official_sample", "gurgutan-sunnah-ar-en",
                          "ibnmajah-completion", "ctan-hadith"):
            assert forbidden not in serialized, f"Translation metadata survived in prepared manifest: {forbidden}"

        for record_file in (prepared / "records").glob("*.jsonl"):
            for line_no, raw in enumerate(record_file.read_text(encoding="utf-8").splitlines(), 1):
                if not raw.strip():
                    continue
                row = json.loads(raw)
                if row.get("type", "hadith") != "hadith":
                    continue
                for forbidden in (
                    "english", "urdu", "bangla", "narrator_en", "isnad_en", "matn_en",
                    "editorial_translations", "search_contexts",
                ):
                    assert forbidden not in row, (record_file.name, line_no, forbidden)
                assert str(row.get("arabic") or "").strip(), (record_file.name, line_no, "missing Arabic")

        subprocess.run([
            sys.executable, str(ROOT / "tools/build_hadith.py"),
            "--source", str(prepared), "--output", str(db_path)
        ], check=True, cwd=ROOT)

        generated = json.loads((tmp / "hadith-manifest.json").read_text(encoding="utf-8"))
        assert generated["schema_version"] == 3
        assert generated["arabic_only"] is True
        assert generated["language_coverage"] == ["ar"]
        assert generated["records"] == expected_total
        assert generated["collections"] == 10
        assert generated["runtime_network_required"] is False

        db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert db.execute("PRAGMA user_version").fetchone()[0] == 3
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            assert "editorial_translation" not in tables
            assert "search_context" not in tables
            columns = {row[1] for row in db.execute("PRAGMA table_info(hadith)")}
            for forbidden in ("english", "urdu", "bangla", "narrator_en", "isnad_en", "matn_en"):
                assert forbidden not in columns
            assert db.execute("SELECT count(*) FROM hadith").fetchone()[0] == expected_total
            assert db.execute("SELECT count(*) FROM collection").fetchone()[0] == 10
            assert not db.execute("PRAGMA foreign_key_check").fetchall()

            for collection_id in CORE_IDS:
                installed = dict(db.execute(
                    "SELECT record_number,arabic FROM hadith WHERE collection_id=?",
                    (collection_id,)
                ))
                assert installed == core_records[collection_id], f"{collection_id}: Arabic source drift"

            installed_he = dict(db.execute(
                "SELECT record_number,arabic FROM hadith WHERE collection_id='hadeethenc'"
            ))
            assert installed_he == {str(k): v["arabic"] for k, v in he_records.items()}

            # Arabic phrase index must contain actual source tokens and no translation tables exist.
            sample = db.execute(
                "SELECT rowid,arabic FROM hadith WHERE collection_id='bukhari' ORDER BY rowid LIMIT 1"
            ).fetchone()
            assert sample
            tokens = re.findall(r"[\u0621-\u064A]{3,}", plain_identity(sample[1]))
            assert tokens
            indexed = db.execute(
                "SELECT count(*) FROM search_token WHERE hadith_rowid=?",
                (sample[0],)
            ).fetchone()[0]
            assert indexed > 0
        finally:
            db.close()

    runtime = (ROOT / "app/src/main/java/com/aaris/quran/HadithStore.java").read_text(encoding="utf-8")
    ui = (ROOT / "app/src/main/java/com/aaris/quran/MainActivity.java").read_text(encoding="utf-8")
    export = (ROOT / "app/src/main/java/com/aaris/quran/ResearchExport.java").read_text(encoding="utf-8")
    for forbidden in (
        "editorial_translation", "search_context", "DisplayTranslation",
        "MatchChoice", "boolean reference,meaning", ".meaning",
    ):
        assert forbidden not in runtime
    assert "HadithStore.DisplayTranslation" not in ui
    assert "translation is not installed for this record" not in ui
    assert "HadithStore.DisplayTranslation" not in export
    print(json.dumps({
        "arabic_only": True,
        "core_records": 62169,
        "hadeethenc_records": len(he_records),
        "total_records": expected_total,
        "language_coverage": ["ar"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
