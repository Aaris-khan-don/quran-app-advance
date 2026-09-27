#!/usr/bin/env python3
"""Exercise source tampering and wrong-record rejection against frozen real snapshots."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from hadith_english_supplements import (
    CTAN_PARALLEL, GURGUTAN, IBNMAJAH_COMPLETION,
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

    def test_ibnmajah_completion_is_exactly_the_missing_set(self):
        completion = load_ibnmajah_completion(DEFAULT_SOURCE, self.core)
        rows = completion["records"]["ibnmajah"]
        expected = {
            "43","72","316","444","588","826","839","1094","1215","1430","1448",
            "1619","1620","1642","1726","1918","1919","1945","2070","2071","2481",
            "2488","2532","2612","2686","2687","2713","2811","2843","2844","3432",
            "3574","3575","3577","4227","4303",
        }
        self.assertEqual(set(rows), expected)
        self.assertEqual(len(rows), 36)
        self.assertTrue(all(row["source_ref"] for row in rows.values()))
        self.assertTrue(any(
            row["origin"] == "ai-literal-crosschecked" for row in rows.values()
        ))
        for number in ("43","72","316","444","588","826","839","1448","2532","2713"):
            self.assertIn("\n\n", rows[number]["text"])
            self.assertTrue(rows[number].get("editorial_cleanup"))
        self.assertNotIn("(as no)", rows["43"]["text"])

    def test_ibnmajah_completion_rejects_wrong_target_arabic(self):
        target = self.changed_snapshot(
            IBNMAJAH_COMPLETION,
            lambda rows: rows[0].update(local_arabic=rows[1]["local_arabic"]),
        )
        with self.assertRaises(ValueError):
            load_ibnmajah_completion(DEFAULT_SOURCE, self.core, target)

    def test_ibnmajah_completion_rejects_text_mutation(self):
        target = self.changed_snapshot(
            IBNMAJAH_COMPLETION,
            lambda rows: rows[0].update(text="Changed completion wording"),
        )
        # changed_snapshot updates only the outer manifest checksum; row validation must still
        # reject changed target/source semantics because the archived row is no longer the
        # frozen approved snapshot.
        with self.assertRaises(ValueError):
            load_ibnmajah_completion(DEFAULT_SOURCE, self.core, target)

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


if __name__ == "__main__":
    unittest.main()
