#!/usr/bin/env python3
"""Exercise source tampering and wrong-record rejection against frozen real snapshots."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from hadith_english_supplements import (
    CTAN_PARALLEL, GURGUTAN, IBNMAJAH_COMPLETION, IBNMAJAH_COMPLETION_NUMBERS,
    load_ctan_parallel, load_gurgutan, load_ibnmajah_completion,
)
from hadeethenc_core_links import match_identity
from prepare_open_hadith_data import DEFAULT_SOURCE, plain_records, source_paths


class SupplementalEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        inventory = json.loads((DEFAULT_SOURCE / "SOURCE.json").read_text())
        cls.core = {
            cid: plain_records(source_paths(DEFAULT_SOURCE, meta["local"]))
            for cid, meta in inventory["collections"].items()
        }

    def changed_snapshot(self, original, change):
        temp = tempfile.TemporaryDirectory(prefix="aaris-supplement-test-")
        self.addCleanup(temp.cleanup)
        target = Path(temp.name) / "snapshot"
        shutil.copytree(original, target)
        path = target / "translations.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        change(rows)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
        manifest_path = target / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        # Deliberately recompute the outer checksum: row identity must fail independently.
        manifest["translations_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest))
        return target

    def test_frozen_counts_and_parallel_attribution(self):
        direct = load_gurgutan(DEFAULT_SOURCE, self.core)
        parallel = load_ctan_parallel(DEFAULT_SOURCE, self.core)
        self.assertEqual({cid: len(rows) for cid, rows in direct["records"].items()},
                         {"ahmad": 1337, "darimi": 0})
        self.assertEqual(len(parallel["records"]["darimi"]), 12)
        for row in parallel["records"]["darimi"].values():
            self.assertIn("outer chain differs; not an darimi-edition translation", row["source_ref"])

        completion = load_ibnmajah_completion(DEFAULT_SOURCE, self.core)
        self.assertEqual(list(completion["records"]["ibnmajah"]), list(IBNMAJAH_COMPLETION_NUMBERS))
        self.assertEqual(len(completion["records"]["ibnmajah"]), 36)
        for row in completion["records"]["ibnmajah"].values():
            self.assertEqual(row["translation_kind"], "aaris_editorial_english")
            self.assertFalse(row["verification"]["grade_transferred"])
            self.assertIn("project-authored English rendering", row["source_ref"])

    def test_source_checksum_cannot_hide_a_swapped_arabic(self):
        def change(rows):
            rows[0]["source_arabic"] = rows[1]["source_arabic"]
            rows[0]["verification"]["source_arabic_sha256"] = hashlib.sha256(
                match_identity(rows[0]["source_arabic"]).encode()
            ).hexdigest()
        target = self.changed_snapshot(GURGUTAN, change)
        with self.assertRaisesRegex(ValueError, "Arabic identity failed"):
            load_gurgutan(DEFAULT_SOURCE, self.core, target)

    def test_english_body_mutation_fails_its_independent_hash(self):
        target = self.changed_snapshot(GURGUTAN, lambda rows: rows[0].update(text="Changed wording"))
        with self.assertRaisesRegex(ValueError, "Invalid/duplicate"):
            load_gurgutan(DEFAULT_SOURCE, self.core, target)

    def test_parallel_source_must_not_become_a_direct_edition_translation(self):
        target = self.changed_snapshot(CTAN_PARALLEL, lambda rows: rows[0].update(display_note="Direct translation"))
        with self.assertRaisesRegex(ValueError, "lost its source distinction"):
            load_ctan_parallel(DEFAULT_SOURCE, self.core, target)

    def test_duplicate_target_fails_even_with_recomputed_outer_checksum(self):
        target = self.changed_snapshot(GURGUTAN, lambda rows: rows.append(rows[0]))
        with self.assertRaisesRegex(ValueError, "Invalid/duplicate"):
            load_gurgutan(DEFAULT_SOURCE, self.core, target)

    def test_ibnmajah_editorial_text_cannot_change_after_outer_checksum_is_recomputed(self):
        target = self.changed_snapshot(
            IBNMAJAH_COMPLETION, lambda rows: rows[0].update(text="Changed editorial wording")
        )
        with self.assertRaisesRegex(ValueError, "translation hash mismatch"):
            load_ibnmajah_completion(DEFAULT_SOURCE, self.core, target)


if __name__ == "__main__":
    unittest.main()
