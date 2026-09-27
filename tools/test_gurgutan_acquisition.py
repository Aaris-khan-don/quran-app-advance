#!/usr/bin/env python3
"""Regression tests for missing source translations and false Arabic identity links."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import acquire_gurgutan_ahmad_darimi as acquisition
from hadeethenc_core_links import _build_core_index, match_identity
from hadith_translation_identity import verify_pair


WORDS = "حدثنا عبدالله قال حدثنا محمد عن عائشة قالت سمعت رسول الله يقول هذا كلام مفصل في بيان العلم والعمل والصلاة والصدقة والصدق والبر وحفظ الحق والأمانة بين الناس في جميع الأحوال".split()
ARABIC = " ".join(WORDS)


def core_index(records):
    identities = defaultdict(list)
    for number, arabic in records.items():
        identities[match_identity(arabic)].append(number)
    return _build_core_index(records), identities


def source_row(uid, arabic=ARABIC, text="A fixed source translation."):
    return {
        "arabic": arabic, "text": text, "dataset_line": uid,
        "book_id": 8, "book_title_en": "Musnad Ahmad ibn Hanbal",
        "hadith_uid": uid, "hadith_book_id": 1, "hadith_chapter_id": 1,
        "chapter_name_en": "Chapter", "narrator_en": "It was narrated that:",
    }


class SourceCoverageTests(unittest.TestCase):
    def test_darimi_is_selected_but_empty_english_is_not_usable(self):
        rows = [{"book_id": 9, "book_title_en": "Sunan al-Darimi",
                 "hadith_text_ar": ARABIC, "hadith_text_en": "", "hadith_narrator_en": ""},
                {"book_id": "9", "book_title_en": "Sunan al-Darimi",
                 "hadith_text_ar": ARABIC, "hadith_text_en": "  ", "hadith_narrator_en": ""}]
        archive = gzip.compress("\n".join(json.dumps(row) for row in rows).encode())
        selected, diagnostics, samples = acquisition.select_source_rows(archive)
        self.assertEqual(selected["darimi"], [])
        self.assertEqual(diagnostics["darimi"], {
            "selected_rows": 2, "empty_arabic_rows": 0,
            "empty_english_rows": 2, "usable_rows": 0,
        })
        self.assertEqual(samples["darimi"][0]["book_id_type"], "int")
        self.assertEqual(samples["darimi"][0]["hadith_text_en_repr"], "''")

    def test_id_title_conflict_is_not_silently_routed(self):
        with self.assertRaisesRegex(ValueError, "id/title conflict"):
            acquisition.target_collection({"book_id": 9, "book_title_en": "Musnad Ahmad ibn Hanbal"})

    def test_float_or_boolean_book_id_is_not_integer_coerced(self):
        for invalid in (9.7, 9.0, True):
            self.assertIsNone(acquisition.target_collection({"book_id": invalid, "book_title_en": "Sunan al-Darimi"}))

    def test_bad_cached_pin_preserves_previous_output_without_network(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "previous"
            output.mkdir()
            marker = output / "translations.jsonl"
            marker.write_text("existing verified snapshot\n")
            data, card = root / "data.gz", root / "card.md"
            data.write_bytes(b"changed source")
            card.write_text("license: mit\n")
            with patch("sys.argv", ["acquire", "--dataset-file", str(data), "--dataset-card-file", str(card), "--output", str(output)]), patch.object(acquisition, "fetch", side_effect=AssertionError("Network forbidden")):
                with self.assertRaisesRegex(ValueError, "Pinned dataset bytes changed"):
                    acquisition.main()
            self.assertEqual(marker.read_text(), "existing verified snapshot\n")


class ArabicIdentityTests(unittest.TestCase):
    def test_full_identity_survives_vowels_and_punctuation(self):
        metrics = verify_pair(ARABIC, ARABIC.replace("قال", "قَالَ", 1) + ".")
        self.assertEqual(metrics["method"], "exact")

    def test_exact_span_of_longer_record_is_not_full_translation(self):
        self.assertIsNone(verify_pair(ARABIC, ARABIC + " زيادة"))
        self.assertIsNone(verify_pair(ARABIC + " زيادة", ARABIC))

    def test_a_single_changed_negation_is_rejected_even_with_high_coverage(self):
        left = WORDS[:12] + ["لا"] + WORDS[12:]
        right = WORDS[:12] + ["قد"] + WORDS[12:]
        self.assertIsNone(verify_pair(" ".join(left), " ".join(right)))

    def test_a_single_changed_number_is_rejected_even_with_high_coverage(self):
        left = WORDS[:12] + ["3"] + WORDS[12:]
        right = WORDS[:12] + ["4"] + WORDS[12:]
        self.assertIsNone(verify_pair(" ".join(left), " ".join(right)))

    def test_inserted_substantive_word_is_rejected(self):
        changed = WORDS[:12] + ["ولكن"] + WORDS[12:]
        self.assertIsNone(verify_pair(ARABIC, " ".join(changed)))

    def test_reordering_is_not_identity(self):
        self.assertIsNone(verify_pair(ARABIC, " ".join(WORDS[:12] + list(reversed(WORDS[12:])))))

    def test_duplicate_exact_records_are_ambiguous(self):
        index, identities = core_index({"1": ARABIC, "2": ARABIC})
        self.assertEqual(acquisition.strict_collection_match(ARABIC, index, identities)["status"], "ambiguous_exact")

    def test_unique_exact_record_can_outweigh_partial_candidate(self):
        index, identities = core_index({"1": " ".join(WORDS[:15]), "2": ARABIC})
        match = acquisition.strict_collection_match(ARABIC, index, identities)
        self.assertEqual((match["status"], match["number"]), ("exact", "2"))

    def test_colliding_source_rows_are_quarantined_even_when_english_equal(self):
        with patch.object(acquisition, "load_core", return_value=({"1": ARABIC}, [])):
            rows, stats, _ = acquisition.acquire_rows({"ahmad": [source_row(1), source_row(2)], "darimi": []}, {})
        self.assertEqual(rows, [])
        self.assertEqual(stats["ahmad"]["collision_source_rows_rejected"], 2)


if __name__ == "__main__":
    unittest.main()
