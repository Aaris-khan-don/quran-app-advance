#!/usr/bin/env python3
"""Network-free regression test for Sunnah.com API normalization."""
import io
import json
import tempfile
from pathlib import Path

from acquire_sunnah_api import normalize_collection, title_key


def main():
    with tempfile.TemporaryDirectory(prefix="aaris-sunnah-importer-") as scratch:
        folder = Path(scratch) / "test"
        folder.mkdir()

        collection = {
            "name": "test",
            "collection": [
                {"lang": "en", "title": "Test Collection"},
                {"lang": "ar", "title": "مجموعة اختبار"},
            ],
        }
        books = [{
            "bookNumber": "1",
            "book": [
                {"lang": "en", "name": "Test Book"},
                {"lang": "ar", "name": "كتاب اختبار"},
            ],
        }]
        chapters = [{
            "bookNumber": "1",
            "chapterId": "1",
            "chapter": [
                {"lang": "en", "chapterTitle": "Test Chapter"},
                {"lang": "ar", "chapterTitle": "باب اختبار"},
            ],
        }]
        hadith = {
            "collection": "test",
            "hadithNumber": "1",
            "bookNumber": "1",
            "chapterId": "1",
            "hadith": [
                {
                    "lang": "ar",
                    "urn": 101,
                    "body": "<p>نص عربي تجريبي</p>",
                    "grades": [{"graded_by": "Test Grader", "grade": "Sahih"}],
                },
                {"lang": "eng", "urn": 102, "body": "<p>Verified English translation</p>"},
                {"lang": "urdu", "urn": 103, "body": "<p>مصدقہ اردو ترجمہ</p>"},
                {"lang": "hindi", "urn": 104, "body": "<p>सत्यापित हिंदी अनुवाद</p>"},
                {"lang": "fr", "urn": 105, "body": "<p>Traduction française vérifiée</p>"},
            ],
        }

        (folder / "collection.json").write_text(
            json.dumps(collection, ensure_ascii=False), encoding="utf-8")
        (folder / "books.json").write_text(
            json.dumps(books, ensure_ascii=False), encoding="utf-8")
        (folder / "chapters.json").write_text(
            json.dumps(chapters, ensure_ascii=False), encoding="utf-8")
        (folder / "hadiths.jsonl.raw").write_text(
            json.dumps(hadith, ensure_ascii=False) + "\n", encoding="utf-8")

        output = io.StringIO()
        result = normalize_collection(
            folder,
            {title_key("Test Collection"): "test_group"},
            "api-v1-test",
            "api-v1-test",
            output,
        )
        rows = [json.loads(line) for line in output.getvalue().splitlines() if line.strip()]
        hadith_rows = [row for row in rows if row.get("type") == "hadith"]
        assert len(hadith_rows) == 1
        row = hadith_rows[0]

        assert row["arabic"] == "نص عربي تجريبي"
        assert row["english"] == "Verified English translation"
        assert row["urdu"] == "مصدقہ اردو ترجمہ"
        assert row["bangla"] is None

        editorial = {item["language"]: item for item in row["editorial_translations"]}
        assert set(editorial) == {"hi", "fr"}
        assert editorial["hi"]["text"] == "सत्यापित हिंदी अनुवाद"
        assert editorial["fr"]["text"] == "Traduction française vérifiée"
        assert all(item["status"] == "released" for item in editorial.values())
        assert all(item["source_ref"].startswith("sunnah-api:test:1:") for item in editorial.values())

        refs = {(item["scheme"], item["value"]) for item in row["references"]}
        assert ("sunnah-api-ref", "test:1") in refs
        assert ("sunnah-api-urn-hi", "104") in refs
        assert ("sunnah-api-urn-fr", "105") in refs
        assert row["grades"][0]["grader"] == "Test Grader"
        assert row["grades"][0]["grade"] == "Sahih"

        assert result[0] == "test"
        assert result[2] == 1
        assert result[3] == ["ar", "en", "fr", "hi", "ur"]

    print("Sunnah importer multilingual normalization: PASS")


if __name__ == "__main__":
    main()
