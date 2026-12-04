#!/usr/bin/env python3
"""Offline corruption tests for the Quran alignment release gate.

These tests exercise risks that can silently show a different Arabic word, break the
Hindi reading order, or hide unfinished content. They do not assert theological review.
"""
import unittest
import copy
import json
import re
from easy_hindi_markup import parse_clause
from validate_easy_hindi import InvalidContent, canonical_words, check_row
from build_easy_hindi import ROOT, expanded
from easy_hindi_notes import lexical, enrich, key
from easy_hindi_clauses import refine

class AlignmentReleaseGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.canonical = canonical_words()

    def fixture(self):
        marked = '{2}हम{1} सिर्फ़ तेरी{2} इबादत करते हैं{3} और सिर्फ़ तुझसे{4} मदद माँगते हैं।'
        clause = parse_clause(marked, 1, 4)
        clause.update(startWord=1, endWord=4, connector=None,
                      note='इबादत और मदद के लिए हम अल्लाह ही की ओर लौटते हैं।')
        return {'ref':'1:5', 'fullAyahEasy':clause['clauseHindi'],
                'teacherSummary':'हम सिर्फ़ अल्लाह की इबादत करते हैं और उससे मदद माँगते हैं।',
                'clauses':[clause]}

    def test_arabic_body_excludes_prefatory_bismillah(self):
        self.assertEqual(len(self.canonical['1:1']), 4)
        self.assertEqual(len(self.canonical['7:1']), 1)
        self.assertEqual(len(self.canonical['8:1']), 18)
        self.assertEqual(len(self.canonical['9:1']), 9)
        self.assertEqual(len(self.canonical['8:6']), 12)
        self.assertEqual(len(self.canonical['20:1']), 1)

    def test_previous_extension_keeps_all_1010_ayahs_through_taha(self):
        # A stale ten-surah scope can otherwise pass every old alignment test.
        extension = {ref for ref in self.canonical if 11 <= int(ref.split(':')[0]) <= 20}
        self.assertEqual(len(extension), 1010)
        for surah, last in ((11,123),(12,111),(13,43),(14,52),(15,99),
                            (16,128),(17,111),(18,110),(19,98),(20,135)):
            self.assertIn(f'{surah}:1', extension)
            self.assertIn(f'{surah}:{last}', extension)
            self.assertNotIn(f'{surah}:{last+1}', self.canonical)

    def test_previous_extension_keeps_all_986_ayahs_through_rum(self):
        # Both ends of every new surah must participate in the release gate.
        extension = {ref for ref in self.canonical if 21 <= int(ref.split(':')[0]) <= 30}
        self.assertEqual(len(extension), 986)
        for surah, last in ((21,112),(22,78),(23,118),(24,64),(25,77),
                            (26,227),(27,93),(28,88),(29,69),(30,60)):
            self.assertIn(f'{surah}:1', extension)
            self.assertIn(f'{surah}:{last}', extension)
            self.assertNotIn(f'{surah}:{last+1}', self.canonical)

    def test_complete_quran_reaches_nas_without_missing_final_extension(self):
        # A stale partial scope otherwise passes the earlier range checks.
        extension = {ref for ref in self.canonical if int(ref.split(':')[0]) >= 31}
        self.assertEqual(len(self.canonical), 6236)
        self.assertEqual(len(extension), 2767)
        self.assertEqual({int(ref.split(':')[0]) for ref in extension}, set(range(31, 115)))
        self.assertEqual(sum(len(self.canonical[ref]) for ref in extension), 24618)
        self.assertEqual(sum(map(len, self.canonical.values())), 77433)
        self.assertIn('31:1', extension)
        self.assertIn('114:6', extension)
        self.assertNotIn('114:7', self.canonical)
        self.assertNotIn('115:1', self.canonical)

    def test_split_hindi_realization_and_reordering_are_valid(self):
        row = self.fixture()
        self.assertEqual(check_row(row, self.canonical)['groups'], 4)
        target_ids = [part[0] for part in row['clauses'][0]['hindi']]
        self.assertEqual(target_ids, [2, 1, 2, 3, 4])
        check_row(expanded(row, self.canonical[row['ref']]), self.canonical)

    def test_pending_is_never_release_ready_by_default(self):
        row = self.fixture()
        del row['clauses'][0]['links']; del row['clauses'][0]['hindi']
        with self.assertRaisesRegex(InvalidContent, 'alignment not authored'):
            check_row(row, self.canonical)
        self.assertEqual(check_row(row, self.canonical, allow_pending=True)['pendingClauses'], 1)

    def test_source_word_cannot_disappear(self):
        row = self.fixture(); row['clauses'][0]['links'].pop()
        with self.assertRaisesRegex(InvalidContent, 'omit final'):
            check_row(row, self.canonical)

    def test_source_groups_cannot_overlap(self):
        row = self.fixture(); row['clauses'][0]['links'][0][1] = 2
        with self.assertRaisesRegex(InvalidContent, 'overlap'):
            check_row(row, self.canonical)

    def test_unknown_hindi_link_is_rejected(self):
        row = self.fixture(); row['clauses'][0]['hindi'][0][0] = 99
        with self.assertRaisesRegex(InvalidContent, 'unknown or cross-clause'):
            check_row(row, self.canonical)

    def test_displayed_text_must_reconstruct_exactly(self):
        row = self.fixture(); row['clauses'][0]['hindi'][0][1] = 'तुम'
        with self.assertRaisesRegex(InvalidContent, 'reconstruct'):
            check_row(row, self.canonical)
        row = self.fixture(); row['fullAyahEasy'] += ' और भी।'
        with self.assertRaisesRegex(InvalidContent, 'reconstruct fullAyahEasy'):
            check_row(row, self.canonical)

    def test_expanded_arabic_text_cannot_be_normalized_or_replaced(self):
        row = self.fixture(); out = expanded(row, self.canonical[row['ref']])
        out['clauses'][0]['arTokens'][0]['text'] = 'اياك'
        with self.assertRaisesRegex(InvalidContent, 'canonical'):
            check_row(out, self.canonical)

    def test_expanded_colors_and_target_groups_must_agree(self):
        row = self.fixture(); out = expanded(row, self.canonical[row['ref']])
        out['clauses'][0]['hiTokens'][0]['color'] = '#FFFFFF'
        with self.assertRaisesRegex(InvalidContent, 'colors differ'):
            check_row(out, self.canonical)
        out = expanded(row, self.canonical[row['ref']])
        out['clauses'][0]['hiTokens'][0]['wordIds'] = ['w3']
        with self.assertRaisesRegex(InvalidContent, 'wordIds do not match'):
            check_row(out, self.canonical)

    def test_reader_text_rejects_notes_and_heavy_words(self):
        for bad in ('तथा', 'निश्चय ही', '(यहाँ अर्थ)', '[12]'):
            row = self.fixture(); row['teacherSummary'] = bad
            with self.assertRaises(InvalidContent):
                check_row(row, self.canonical)

    def test_markup_requires_coverage_even_when_text_looks_complete(self):
        with self.assertRaisesRegex(ValueError, 'omitted'):
            parse_clause('{2}हम इबादत करते हैं{3} और सिर्फ़ तुझसे{4} मदद माँगते हैं।', 1, 4)
        with self.assertRaisesRegex(ValueError, 'Conflicting definitions'):
            parse_clause('{1-2}हम तेरी इबादत करते हैं{1} तेरी{3-4} और तुझसे मदद माँगते हैं।', 1, 4)

    def test_learning_base_meanings_do_not_merge_different_vowels(self):
        self.assertEqual(lexical('مِنْ')[0], 'से या में से')
        self.assertEqual(lexical('مَنْ')[0], 'जो या कौन')
        self.assertIsNone(lexical('قُبُلًا'))
        self.assertIsNotNone(lexical('قَبْلِ'))

    def test_known_word_inside_group_does_not_claim_group_meaning_is_individual(self):
        marked = '{1-4}अल्लाह के नाम से, जो बहुत मेहरबान, बहुत रहम करने वाला है।'
        clause = parse_clause(marked, 1, 4)
        clause.update(startWord=1, endWord=4, connector=None, note='अल्लाह के नाम से शुरुआत है।')
        row = {'ref':'1:1','fullAyahEasy':clause['clauseHindi'],
               'teacherSummary':'अल्लाह के नाम से शुरुआत है।','clauses':[clause]}
        enrich(row, self.canonical['1:1'])
        out = expanded(row, self.canonical['1:1'])
        check_row(out, self.canonical)
        name = out['clauses'][0]['arTokens'][1]
        self.assertEqual(name['baseMeaning'], 'अल्लाह')
        self.assertEqual(name['meaningScope'], 'aligned_phrase')
        self.assertEqual(name['contextMeaning'], name['groupMeaning'])
        self.assertEqual(out['clauses'][0]['hiTokens'][0]['wordIds'], ['w1','w2','w3','w4'])

    def test_shared_attribute_words_do_not_invent_the_subject(self):
        # 7:109 describes a magician as alim; 9:128 describes the Messenger as rahim.
        # A lexical note must not silently replace either subject with Allah.
        for form in ('عَلِيمٌ', 'رَّحِيمٌ', 'حَلِيمٌ'):
            base, note = lexical(form)
            self.assertNotIn('अल्लाह', note)
            self.assertNotEqual(base, 'सब जानने वाला')

    def test_reviewed_popup_meanings_in_the_android_pack(self):
        cases = [(11, 119, 13, 'जिन्न'), (12, 26, 13, 'फाड़ी गई'),
                 (12, 27, 4, 'फाड़ी गई'), (12, 28, 4, 'फाड़ी गई'),
                 (17, 7, 11, 'दूसरा या बाद वाला')]
        assets = ROOT / 'app/src/main/assets/easy-hindi'
        for surah, ayah, word, base in cases:
            pack = json.loads((assets / f'{surah:03}.json').read_text())
            row = pack['verses'][str(ayah)]
            with self.subTest(surah=surah, ayah=ayah, word=word):
                link = next(link for clause in row['clauses'] for link in clause['links']
                            if link[0] <= word <= link[1])
                self.assertEqual(link[4], base)

    def test_reviewed_hindi_keeps_the_referent_and_the_object(self):
        cases = [(20, 39, 'फिर संदूक को नदी में डाल दो'),
                 (24, 43, 'ओलों के पहाड़ों से ओले उतारता है')]
        assets = ROOT / 'app/src/main/assets/easy-hindi'
        for surah, ayah, phrase in cases:
            pack = json.loads((assets / f'{surah:03}.json').read_text())
            with self.subTest(surah=surah, ayah=ayah):
                self.assertIn(phrase, pack['verses'][str(ayah)]['fullAyahEasy'])

    def test_reviewed_god_name_links_do_not_absorb_human_subjects(self):
        # A paragraph can be correct while tapping Allah wrongly teaches वे/तुम.
        # This catches the actual data error found in the first ten juz.
        pronoun = re.compile(r'(?<!\S)(?:वे|वह|तुम|हम|हमने|तुमने|उन्होंने)(?!\S)')
        for surah in range(2, 10):
            rows = json.loads((ROOT/f'source-vault/easy-hindi/surah-{surah:03}.json').read_text())
            for row in rows:
                if surah == 9 and int(row['ref'].split(':')[1]) > 92:
                    continue
                for clause in row['clauses']:
                    for first, last, gloss, *notes in clause['links']:
                        if first == last and key(self.canonical[row['ref']][first-1]) in {'الله','والله','بالله','لله'}:
                            with self.subTest(ref=row['ref'], word=first):
                                self.assertIsNone(pronoun.search(gloss), gloss)

    def test_reviewed_verb_subjects_survive_clause_and_export_compilation(self):
        # Both directions of a tap use the same group. A subject must stay on its
        # verb after clause splitting/enrichment, not leak onto a nearby name.
        cases = [('3:157',2,'तुम'), ('5:106',32,'वे'), ('5:106',37,'हम'),
                 ('5:107',15,'वे'), ('5:107',22,'हमने'), ('9:61',12,'वे')]
        for ref, word, pronoun in cases:
            surah, ayah = map(int, ref.split(':'))
            source = json.loads((ROOT/f'source-vault/easy-hindi/surah-{surah:03}.json').read_text())[ayah-1]
            row = enrich(refine(copy.deepcopy(source)), self.canonical[ref])
            result = expanded(row, self.canonical[ref])
            check_row(result, self.canonical)
            arabic = {token['id']:token for clause in result['clauses'] for token in clause['arTokens']}
            hindi = [token['text'] for clause in result['clauses'] for token in clause['hiTokens']
                     if token['linkId'] == f'w{word}']
            with self.subTest(ref=ref, word=word):
                self.assertRegex(arabic[f'w{word}']['contextMeaning'], rf'(?<!\S){pronoun}(?!\S)')
                self.assertRegex(' '.join(hindi), rf'(?<!\S){pronoun}(?!\S)')

    def test_unknown_member_base_is_explicitly_a_phrase_fallback(self):
        words = self.canonical['6:16']
        line = 'जिससे उस दिन सज़ा टाल दी गई, उस पर अल्लाह ने रहम किया। यही साफ़ कामयाबी है।'
        clause = parse_clause('{1-'+str(len(words))+'}'+line, 1, len(words))
        clause.update(startWord=1, endWord=len(words), connector=None, note='यह पूरी बात का जुड़ा हुआ अर्थ है।')
        row = {'ref':'6:16','fullAyahEasy':line,'teacherSummary':'सज़ा से बचना अल्लाह का रहम है।','clauses':[clause]}
        out = expanded(row, words)
        check_row(out, self.canonical)
        token = out['clauses'][0]['arTokens'][2]
        self.assertEqual(token['baseMeaningScope'], 'aligned_phrase')
        self.assertEqual(token['baseMeaningSource'], 'aligned_phrase')
        self.assertEqual(token['baseMeaning'], token['groupMeaning'])
        token['baseMeaningSource'] = 'lexicon'
        with self.assertRaisesRegex(InvalidContent, 'unqualified phrase base meaning'):
            check_row(out, self.canonical)

    def test_sentence_pauses_split_without_changing_paragraph_or_source_positions(self):
        row = self.fixture()
        clause = parse_clause('{2}हम{1} सिर्फ़ तेरी{2} इबादत करते हैं।{3} और सिर्फ़ तुझसे{4} मदद माँगते हैं।', 1, 4)
        clause.update(startWord=1, endWord=4, connector=None, note='अल्लाह से दुआ है।')
        row['clauses'] = [clause]; row['fullAyahEasy'] = clause['clauseHindi']
        before = row['fullAyahEasy']
        refine(row)
        self.assertEqual([(c['startWord'], c['endWord']) for c in row['clauses']], [(1,2),(3,4)])
        self.assertEqual(row['clauses'][1]['connector'], 'और')
        self.assertEqual(' '.join(c['clauseHindi'] for c in row['clauses']), before)
        check_row(row, self.canonical)

    def test_shared_phrase_is_not_split_at_a_sentence_pause(self):
        row = self.fixture()
        clause = parse_clause('{1-4}हम तेरी इबादत करते हैं। {1-4}और तुझसे मदद माँगते हैं।', 1, 4)
        clause.update(startWord=1, endWord=4, connector=None, note='पूरी बात साथ समझो।')
        row['clauses'] = [clause]; row['fullAyahEasy'] = clause['clauseHindi']
        refine(row)
        self.assertEqual(len(row['clauses']), 1)
        check_row(row, self.canonical)

    def test_reordered_source_groups_are_not_cut_into_wrong_order(self):
        row = self.fixture()
        clause = parse_clause('{3-4}हम तुझसे मदद माँगते हैं। {1-2}और तेरी इबादत करते हैं।', 1, 4)
        clause.update(startWord=1, endWord=4, connector=None, note='हिंदी का क्रम रखा गया है।')
        row['clauses'] = [clause]; row['fullAyahEasy'] = clause['clauseHindi']
        refine(row)
        self.assertEqual(len(row['clauses']), 1)
        check_row(row, self.canonical)

if __name__ == '__main__':
    unittest.main()
