#!/usr/bin/env python3
"""Regression checks for source gloss scope and stable Quran word identities."""
import copy
import hashlib
import json
import sqlite3
import unittest

from build_content import ROOT, align_source_words, source_words, usable_source_value


class QuranGlossMapping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ROOT / 'source-vault/data-quran'
        cls.mapping = json.loads((source / 'word/word.json').read_text())
        cls.arabic = json.loads((source / 'word-text/uthmani-qurancom.json').read_text())
        cls.review = json.loads((ROOT / 'tools/quran_source_gloss_review.json').read_text())
        cls.alignment = cls.review['alignments'][0]
        line = next(line for line in (ROOT / 'source-vault/tanzil/quran-uthmani.txt').read_text().splitlines()
                    if line.startswith('2|181|'))
        cls.body = source_words(line.split('|', 2)[2])
        cls.candidates = sorted((record['position'], key) for key, record in cls.mapping.items()
                                if (record['surah'], record['ayah']) == (2, 181))
        cls.db = sqlite3.connect(f"file:{ROOT / 'app/src/main/assets/quran.sqlite'}?mode=ro", uri=True)
        cls.db.row_factory = sqlite3.Row

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_missing_publisher_markers_are_absence_not_meaning(self):
        for value in (None, '', ' ', '[[MISSING]]', ' [[MISSING]] '):
            self.assertIsNone(usable_source_value(value))
        self.assertEqual(usable_source_value('नहीं पसंद करता'), 'नहीं पसंद करता')
        self.assertEqual(usable_source_value('  original text  '), '  original text  ')

    def test_joined_source_requires_explicit_reviewed_span(self):
        self.assertIsNone(align_source_words(self.body, self.candidates, self.arabic))
        spans = align_source_words(self.body, self.candidates, self.arabic, self.alignment)
        self.assertEqual(spans[:4], [(1, 1, '3287'), (2, 2, '3288'),
                                    (3, 4, '3289'), (5, 5, '3290')])
        self.assertEqual(spans[-1], (14, 14, '3299'))
        self.assertEqual([word for first, last, _ in spans for word in range(first, last + 1)],
                         list(range(1, 15)))

    def test_review_does_not_accept_changed_arabic_or_shifted_coordinates(self):
        arabic = dict(self.arabic)
        arabic['3290'] = arabic['3291']
        with self.assertRaisesRegex(ValueError, 'Arabic mismatch'):
            align_source_words(self.body, self.candidates, arabic, self.alignment)
        changed = copy.deepcopy(self.alignment)
        changed['spans'][3] = [6, 6]
        with self.assertRaisesRegex(ValueError, 'Non-contiguous'):
            align_source_words(self.body, self.candidates, self.arabic, changed)
        with self.assertRaisesRegex(ValueError, 'coordinates changed'):
            align_source_words(self.body[:-1], self.candidates, self.arabic, self.alignment)

    def test_pack_never_exposes_publisher_missing_marker(self):
        self.assertEqual(self.db.execute('PRAGMA user_version').fetchone()[0], 2)
        count = self.db.execute("SELECT count(*) FROM word WHERE gloss_en LIKE '%[[MISSING]]%' "
                                "OR gloss_hi LIKE '%[[MISSING]]%' OR gloss_ur LIKE '%[[MISSING]]%' "
                                "OR transliteration LIKE '%[[MISSING]]%'").fetchone()[0]
        self.assertEqual(count, 0)

    def test_181_restores_following_word_without_fabricating_individual_phrase_gloss(self):
        words = self.db.execute("SELECT * FROM word WHERE ayah_id='Q:2:181' ORDER BY position").fetchall()
        self.assertEqual(len(words), 14)
        self.assertEqual([word['arabic'] for word in words], [token[2] for token in self.body])
        for position in (3, 4):
            word = words[position - 1]
            self.assertEqual(word['mapping_state'], 'SOURCE_ALIGNED_PHRASE_TEXT_ONLY')
            self.assertEqual(word['source_ref'], 'data-quran:023b2f59:3289')
            self.assertTrue(all(word[field] is None for field in ('gloss_hi', 'gloss_en', 'gloss_ur', 'transliteration')))
        self.assertEqual(words[4]['source_ref'], 'data-quran:023b2f59:3290')
        self.assertEqual(words[4]['gloss_hi'], 'उसने सुना उसे')
        self.assertEqual(words[4]['gloss_en'], 'he (has) heard [it]')
        self.assertIsNone(words[4]['gloss_ur'])  # The archived Urdu value is displaced.
        following = self.db.execute("SELECT source_ref,gloss_en FROM word WHERE id='Q:2:182:W:1'").fetchone()
        self.assertEqual(tuple(following), ('data-quran:023b2f59:3300', 'But whoever'))
        phrase = self.db.execute("SELECT first_word,last_word,gloss FROM source_gloss_span "
                                 "WHERE ayah_id='Q:2:181' AND language='hi'").fetchone()
        self.assertEqual(tuple(phrase), (3, 4, 'बाद उसके जो'))

    def test_negation_is_retained_only_on_its_complete_source_phrase(self):
        # Independently written semantic regressions: the negative source phrase
        # cannot become the answer for the affirmative verb or the noun alone.
        for ayah, word, expected in ((190, 12, 'नहीं पसंद करता'),
                                     (236, 2, 'नहीं कोई गुनाह'),
                                     (249, 38, 'नहीं कोई ताक़त')):
            with self.subTest(ayah=ayah):
                raw = self.db.execute('SELECT gloss_hi FROM word WHERE id=?',
                                      (f'Q:2:{ayah}:W:{word}',)).fetchone()[0]
                self.assertIsNone(raw)
                phrase = self.db.execute('SELECT first_word,last_word,gloss FROM source_gloss_span '
                                         'WHERE ayah_id=? AND language=? AND last_word=?',
                                         (f'Q:2:{ayah}', 'hi', word)).fetchone()
                self.assertEqual(tuple(phrase), (word - 1, word, expected))
        self.assertEqual(self.db.execute('SELECT count(*) FROM source_gloss_span').fetchone()[0], 30)

    def test_audio_word_identity_stays_on_published_catalog(self):
        manifest = json.loads((ROOT / 'app/src/main/assets/content-manifest.json').read_text())
        catalog = json.loads((ROOT / 'app/src/main/assets/quran-audio-word-catalog.json').read_text())
        digest = hashlib.sha256()
        rows = self.db.execute("SELECT id,ayah_id,position,arabic FROM word "
                               "WHERE position>0 AND id LIKE '%:W:%' "
                               "AND mapping_state='SOURCE_ALIGNED' ORDER BY id").fetchall()
        for row in rows:
            digest.update(f"{row[0]}\\t{row[1]}\\t{row[2]}\\t{row[3]}\\n".encode())
        self.assertEqual(len(rows), 77326)
        self.assertEqual(digest.hexdigest(), manifest['audio_alignment_sha256'])
        self.assertEqual(manifest['audio_deferred_text_aligned_words'], 21)
        # The catalog pins the same hash; adding text-only source spans must not
        # invalidate previously downloaded word-recitation containers.
        self.assertEqual(digest.hexdigest(), catalog['canonical_quran_alignment_sha256'])


if __name__ == '__main__':
    unittest.main()
