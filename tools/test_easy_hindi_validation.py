#!/usr/bin/env python3
"""Offline corruption tests for the Quran alignment release gate.

These tests exercise risks that can silently show a different Arabic word, break the
Hindi reading order, or hide unfinished content. They do not assert theological review.
"""
import unittest
import copy
import json
import re
import unicodedata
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

    def test_reviewer_marker_is_rejected_even_when_reading_text_reconstructs(self):
        # A malformed shared-owner marker actually leaked into 69:33. All
        # source IDs and paragraph/span reconstruction still passed the gate.
        clause = parse_clause(
            '{1}बेशक वह {6}महान {5}अल्लाह पर {4}ईमान {3}नहीं {4}रखता {2}था,', 1, 6)
        clause.update(startWord=1, endWord=6, connector=None,
                      note='वह महान अल्लाह पर ईमान नहीं रखता था।')
        row = {'ref':'69:33', 'fullAyahEasy':clause['clauseHindi'],
               'teacherSummary':'वह महान अल्लाह पर ईमान नहीं रखता था।',
               'clauses':[clause]}
        check_row(row, self.canonical)
        check_row(expanded(copy.deepcopy(row), self.canonical[row['ref']]), self.canonical)

        clause['hindi'][0][1] = 'बेशक {1+2+4}वह '
        clause['clauseHindi'] = ''.join(part[1] for part in clause['hindi'])
        row['fullAyahEasy'] = clause['clauseHindi']
        for form in ('compact', 'expanded'):
            with self.subTest(form=form):
                candidate = (copy.deepcopy(row) if form == 'compact' else
                             expanded(copy.deepcopy(row), self.canonical[row['ref']]))
                candidate_clause = candidate['clauses'][0]
                fragments = ([part[1] for part in candidate_clause['hindi']] if form == 'compact'
                             else [part['text'] for part in candidate_clause['hiTokens']])
                self.assertEqual(''.join(fragments), candidate_clause['clauseHindi'])
                self.assertEqual(candidate_clause['clauseHindi'], candidate['fullAyahEasy'])
                with self.assertRaisesRegex(InvalidContent, 'reviewer word-link marker'):
                    check_row(candidate, self.canonical)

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
        for bad in ('तथा', 'निश्चय ही', '(यहाँ अर्थ)', '[12]',
                    '{1}अर्थ', '{1-3}अर्थ', '{1+2,4}अर्थ', '{1+2+4}अर्थ'):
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

    def test_compact_group_preserves_reviewed_member_note_and_shared_gloss(self):
        assets = ROOT / 'app/src/main/assets/easy-hindi'
        row = json.loads((assets / '002.json').read_text())['verses']['108']
        clause = next(clause for clause in row['clauses'] if '15' in clause.get('wordMeanings', {}))
        target = next(link for link in clause['links'] if link[:2] == [15, 16])
        self.assertEqual(target[2], 'वह भटक गया')
        self.assertIn('भटकने का अर्थ अगली क्रिया में है', target[3])
        self.assertEqual(clause['wordMeanings']['15']['baseMeaning'], 'तो बेशक')
        self.assertIn('वह वाला सर्वनाम', clause['wordMeanings']['15']['teacherNote'])
        self.assertEqual(clause['wordMeanings']['16']['contextMeaning'], 'भटक गया')
        self.assertIn('भटक गया', clause['wordMeanings']['16']['teacherNote'])

    def test_first_two_paras_clause_notes_follow_the_displayed_range(self):
        pack = json.loads((ROOT / 'app/src/main/assets/easy-hindi/002.json').read_text())
        prefix = 'इस हिस्से को साथ पढ़ो: '
        for number in range(1, 253):
            for clause in pack['verses'][str(number)]['clauses']:
                if clause['note'].startswith(prefix):
                    with self.subTest(ayah=number, start=clause['links'][0][0]):
                        self.assertEqual(clause['note'][len(prefix):],
                                         ''.join(part[1] for part in clause['hindi']))
        first, second = pack['verses']['79']['clauses'][-2:]
        self.assertEqual((first['links'][0][0], first['links'][-1][1]), (16, 20))
        self.assertEqual((second['links'][0][0], second['links'][-1][1]), (21, 24))
        self.assertIn('लिखने', first['note'])
        self.assertIn('कमाई', second['note'])

    def test_juz_ten_has_word_meanings_and_no_unselectable_hindi_words(self):
        assets = ROOT / 'app/src/main/assets/easy-hindi'
        for surah, first, last in ((8, 41, 75), (9, 1, 92)):
            verses = json.loads((assets / f'{surah:03d}.json').read_text())['verses']
            for number in range(first, last + 1):
                with self.subTest(ref=f'{surah}:{number}'):
                    for clause in verses[str(number)]['clauses']:
                        for owner, fragment, *_ in clause['hindi']:
                            if any(ch.isalpha() or ch.isdigit() for ch in fragment):
                                self.assertGreater(owner, 0, fragment)
                        for start, end, gloss, lesson, base in clause['links']:
                            self.assertTrue(base.strip())
                            if start < end:
                                self.assertTrue(lesson.strip())
                                for pos in range(start, end + 1):
                                    member = clause['wordMeanings'][str(pos)]
                                    self.assertTrue(member['baseMeaning'].strip())
                                    self.assertTrue(member['contextMeaning'].strip())

    def focused_juz_rows(self):
        """Walk the four reviewed paras separately, loading at most one surah."""
        metadata = (ROOT/'source-vault/tanzil/quran-data.js').read_text()
        section = metadata.split('QuranData.Juz = [', 1)[1].split('];', 1)[0]
        starts = [tuple(map(int, match))
                  for match in re.findall(r'\[(\d+),\s*(\d+)\]', section)]
        for juz in range(17, 21):
            first, stop = starts[juz-1], starts[juz]
            last_surah = stop[0] if stop[1] > 1 else stop[0]-1
            for surah in range(first[0], last_surah+1):
                path = ROOT/f'app/src/main/assets/easy-hindi/{surah:03}.json'
                verses = json.loads(path.read_text())['verses']
                for number in sorted(map(int, verses)):
                    if first <= (surah, number) < stop:
                        yield juz, f'{surah}:{number}', verses[str(number)]

    def test_focused_juz_seventeen_to_twenty_follow_tanzil_boundaries(self):
        expected = {
            17: ('21:1', '22:78', 190, 2443, 8),
            18: ('23:1', '25:20', 202, 2641, 12),
            19: ('25:21', '27:55', 339, 2611, 8),
            20: ('27:56', '29:45', 171, 2554, 8),
        }
        observed = {}
        for juz, ref, _ in self.focused_juz_rows():
            item = observed.setdefault(juz, [ref, ref, 0, 0, 0])
            item[1] = ref
            item[2] += 1
            item[3] += len(self.canonical[ref])
            item[4] += 4 if ref.endswith(':1') else 0
        self.assertEqual({juz: tuple(row) for juz, row in observed.items()}, expected)

    def test_focused_juz_seventeen_to_twenty_have_no_unselectable_hindi(self):
        for juz, ref, row in self.focused_juz_rows():
            for clause in row['clauses']:
                for owner, fragment, *_ in clause['hindi']:
                    if any(ch.isalpha() or ch.isdigit() for ch in fragment):
                        with self.subTest(juz=juz, ref=ref, fragment=fragment):
                            self.assertGreater(owner, 0)

    def test_focused_juz_seventeen_to_twenty_phrase_members_keep_own_meanings(self):
        for juz, ref, row in self.focused_juz_rows():
            for clause in row['clauses']:
                meanings = clause.get('wordMeanings', {})
                for first, last, gloss, note, base in clause['links']:
                    with self.subTest(juz=juz, ref=ref, first=first, last=last):
                        self.assertTrue(gloss.strip())
                        self.assertTrue(base.strip())
                        self.assertTrue(note.strip())
                        if first == last:
                            continue
                        for position in range(first, last+1):
                            member = meanings.get(str(position))
                            self.assertIsNotNone(member, f'{ref}:W:{position}')
                            for field in ('baseMeaning', 'contextMeaning', 'teacherNote'):
                                self.assertTrue(member.get(field, '').strip(),
                                                f'{ref}:W:{position} missing {field}')

    def test_fatiha_notes_attach_to_the_selected_word(self):
        verses = json.loads((ROOT / 'app/src/main/assets/fatiha-hindi.json').read_text())['verses']
        for clauses in verses.values():
            for clause in clauses:
                for first, last, gloss, note, *_ in clause['links']:
                    self.assertEqual(first, last)
                    self.assertTrue(note.strip())
        praise, _, sustainer, _ = verses['2'][0]['links']
        self.assertIn('तारीफ़', praise[3])
        self.assertIn('पालने', sustainer[3])
        self.assertNotEqual(praise[3], sustainer[3])

    def test_shared_hindi_preposition_points_to_both_arabic_occurrences(self):
        # One written हम can realize both Arabic plural verbs without adding
        # another Hindi subject or broadening either verb's other fragments.
        row = self.fixture()
        before = row['fullAyahEasy']
        row['clauses'][0]['hindi'][0].append([4])
        check_row(row, self.canonical)
        out = expanded(row, self.canonical[row['ref']])
        check_row(out, self.canonical)
        self.assertEqual(out['fullAyahEasy'], before)
        self.assertEqual(out['clauses'][0]['hiTokens'][0]['sharedLinkIds'], ['w4'])
        self.assertEqual(out['clauses'][0]['hiTokens'][0]['sharedWordIds'], ['w4'])
        self.assertEqual(out['clauses'][0]['hiTokens'][0]['linkId'], 'w2')
        self.assertEqual([t['text'].strip() for t in out['clauses'][0]['hiTokens']
                          if t['linkId'] == 'w4' or 'w4' in t.get('sharedLinkIds', [])],
                         ['हम', 'मदद माँगते हैं।'])

    def test_invalid_shared_hindi_owners_are_rejected(self):
        for aliases in ([], [2], [4,4], [99], [0], [True], ['4'], [4.0], None):
            row = self.fixture()
            row['clauses'][0]['hindi'][0].append(aliases)
            with self.subTest(aliases=aliases), self.assertRaises(InvalidContent):
                check_row(row, self.canonical)
        row = self.fixture()
        row['clauses'][0]['hindi'][0] = [0, 'हम', [4]]
        with self.assertRaisesRegex(InvalidContent, 'shared Hindi span'):
            check_row(row, self.canonical)

    def test_alias_only_owner_is_covered_and_export_cannot_drop_it(self):
        row = self.fixture()
        # A Hindi phrase can have a primary and a second owner without a
        # second written occurrence. This fixture checks coverage, not meaning.
        clause = row['clauses'][0]
        clause['hindi'][1] = [2, clause['hindi'][1][1], [1]]
        check_row(row, self.canonical)
        out = expanded(row, self.canonical[row['ref']])
        check_row(out, self.canonical)
        del out['clauses'][0]['hiTokens'][1]['sharedWordIds']
        with self.assertRaisesRegex(InvalidContent, 'shared word IDs'):
            check_row(out, self.canonical)

    def test_shared_hindi_span_prevents_cross_clause_split(self):
        row = self.fixture()
        clause = parse_clause('{1}तेरी {2}हम इबादत करते हैं। {3}और तुझसे {4}मदद माँगते हैं।', 1, 4)
        clause.update(startWord=1, endWord=4, connector=None, note='दोनों क्रियाओं में हम शामिल है।')
        # The first sentence's subject is also owned by the second verb.
        clause['hindi'][1:2] = [[2, 'हम ', [4]], [2, 'इबादत करते हैं। ']]
        row['clauses'] = [clause]
        row['fullAyahEasy'] = clause['clauseHindi']
        before = row['fullAyahEasy']
        refine(row)
        self.assertEqual(len(row['clauses']), 1)
        self.assertEqual(row['fullAyahEasy'], before)
        check_row(row, self.canonical)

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

    def test_juz20_30_popup_homographs_keep_the_reviewed_context(self):
        # Stripping Arabic vowels conflates jinn/Paradise and there/then; a
        # generic worldly-life note also cannot describe the nearest sky.
        # Check both export tokens and the singleton Android popups that ship.
        cases = [(32,13,14,'जिन्न'), (37,158,4,'जिन्न'),
                 (37,158,8,'जिन्न'), (114,6,2,'जिन्न'),
                 (37,6,4,'क़रीब'), (41,12,13,'क़रीबी'), (67,5,4,'क़रीबी'),
                 (68,17,6,'बाग़'), (76,20,3,'वहाँ'), (81,21,2,'वहाँ')]
        for surah, ayah, word, meaning in cases:
            rows = json.loads((ROOT/f'data/easy-hindi/{surah:03}.json').read_text())
            tokens = [t for c in rows[ayah-1]['clauses'] for t in c['arTokens']]
            token = next(t for t in tokens if t['id'] == f'w{word}')
            pack = json.loads((ROOT/f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())
            link = next(l for c in pack['verses'][str(ayah)]['clauses'] for l in c['links']
                        if l[0] <= word <= l[1])
            with self.subTest(ref=f'{surah}:{ayah}', word=word):
                self.assertIn(meaning, token['baseMeaning'])
                if link[0] == link[1]:
                    self.assertIn(meaning, link[4])
                    self.assertEqual(link[3], token['teacherNote'])
                if meaning == 'वहाँ':
                    self.assertNotIn('अगला पड़ाव', token['teacherNote'])
                if meaning == 'जिन्न':
                    self.assertNotIn('हमेशा के अच्छे ठिकाने', token['teacherNote'])

    def test_juz20_30_context_notes_do_not_turn_statements_into_addresses(self):
        statements = [(34,26,4),(35,34,9),(36,16,2),(41,14,16),(41,30,4),
                      (42,15,20),(43,14,3),(46,13,4),(68,32,9),(72,3,4),(76,10,4)]
        for surah, ayah, word in statements:
            pack = json.loads((ROOT/f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())
            link = next(l for c in pack['verses'][str(ayah)]['clauses'] for l in c['links']
                        if l[0] == l[1] == word)
            with self.subTest(ref=f'{surah}:{ayah}', word=word):
                self.assertNotIn('दुआ में', link[3])
                self.assertIn('हमारा', link[4])
        # Actual direct addresses continue to carry the original prayer note.
        pack = json.loads((ROOT/'app/src/main/assets/easy-hindi/060.json').read_text())
        link = next(l for c in pack['verses']['5']['clauses'] for l in c['links']
                    if l[0] == l[1] == 1)
        self.assertIn('दुआ में', link[3])

    def test_luqman_phrase_members_all_have_individual_meanings(self):
        pack = json.loads((ROOT/'app/src/main/assets/easy-hindi/031.json').read_text())
        groups = members = 0
        for verse in pack['verses'].values():
            for clause in verse['clauses']:
                meanings = clause.get('wordMeanings', {})
                for first, last, *_ in clause['links']:
                    if first == last:
                        continue
                    groups += 1
                    for position in range(first, last + 1):
                        members += 1
                        member = meanings.get(str(position))
                        self.assertIsNotNone(member, f'missing 31 phrase member {position}')
                        self.assertTrue(member['baseMeaning'].strip())
                        self.assertTrue(member['contextMeaning'].strip())
                        self.assertTrue(member['teacherNote'].strip())
        self.assertEqual(groups, 1)
        self.assertEqual(members, 2)

        verse = pack['verses']['31']
        self.assertIn('बेशक इसमें ', verse['fullAyahEasy'])
        self.assertNotIn('बेशक इस में ', verse['fullAyahEasy'])
        joined = ''.join(segment[1] for clause in verse['clauses'] for segment in clause['hindi'])
        self.assertIn('बेशक इसमें ', joined)
        self.assertTrue(any(segment[0] == 15 and segment[1] == 'इस'
                            for clause in verse['clauses'] for segment in clause['hindi']))
        self.assertTrue(any(segment[0] == 14 and segment[1].startswith('में')
                            for clause in verse['clauses'] for segment in clause['hindi']))

    def test_sajdah_phrase_members_all_have_individual_meanings(self):
        pack = json.loads((ROOT/'app/src/main/assets/easy-hindi/032.json').read_text())
        groups = members = 0
        for verse in pack['verses'].values():
            for clause in verse['clauses']:
                meanings = clause.get('wordMeanings', {})
                for first, last, *_ in clause['links']:
                    if first == last:
                        continue
                    groups += 1
                    for position in range(first, last + 1):
                        members += 1
                        member = meanings.get(str(position))
                        self.assertIsNotNone(member, f'missing 32 phrase member {position}')
                        self.assertTrue(member['baseMeaning'].strip())
                        self.assertTrue(member['contextMeaning'].strip())
                        self.assertTrue(member['teacherNote'].strip())
        self.assertEqual(groups, 0)
        self.assertEqual(members, 0)

        verse = pack['verses']['26']
        self.assertIn('बेशक इसमें ', verse['fullAyahEasy'])
        self.assertNotIn('बेशक इस में ', verse['fullAyahEasy'])
        joined = ''.join(segment[1] for clause in verse['clauses'] for segment in clause['hindi'])
        self.assertIn('बेशक इसमें ', joined)
        self.assertTrue(any(segment[0] == 15 and segment[1] == 'इस'
                            for clause in verse['clauses'] for segment in clause['hindi']))
        self.assertTrue(any(segment[0] == 14 and segment[1].startswith('में')
                            for clause in verse['clauses'] for segment in clause['hindi']))

        ma = next(link for clause in pack['verses']['9']['clauses']
                  for link in clause['links'] if link[:2] == [13, 13])
        self.assertEqual(ma[4], 'ज़ोर देने वाला कण')
        self.assertEqual(ma[2], 'कम पर ज़ोर')
        self.assertIn('कितना कम', ma[3])

    def test_juz20_30_phrase_meanings_do_not_masquerade_as_one_word(self):
        # The focused review split these former groups into individual words.
        # Keep the original semantic guard: min is not the forgiveness verb,
        # and the cognate noun hajran is not the good-manner adjective.
        rows = json.loads((ROOT/'data/easy-hindi/071.json').read_text())
        row = next(row for row in rows if row['ref'] == '71:4')
        tokens = {t['id']:t for c in row['clauses'] for t in c['arTokens']}
        for word, base, context, note in (
            ('w1', 'वह माफ़ करे', 'अल्लाह माफ़ कर देगा', 'कर्ता अल्लाह है, नूह नहीं'),
            ('w2', 'तुम्हारे लिए', 'तुम्हारे', 'माफ़ी तुम्हारे लिए'),
            ('w3', 'से / में से', 'गुनाहों की माफ़ी का संबंध', 'अकेले इसका अर्थ गुनाह नहीं'),
            ('w4', 'तुम्हारे गुनाह', 'तुम्हारे गुनाह', 'गुनाहों का माफ़ी से संबंध मिन'),
        ):
            with self.subTest(ref='71:4', word=word):
                token = tokens[word]
                self.assertEqual(token['baseMeaning'], base)
                self.assertEqual(token['contextMeaning'], context)
                self.assertIn(note, token['teacherNote'])
                self.assertEqual(token['baseMeaningScope'], 'word')
                for field in ('groupId', 'meaningScope', 'groupMeaning'):
                    self.assertNotIn(field, token)
        self.assertNotIn('माफ़', tokens['w3']['baseMeaning'])
        hindi = {t['text'].strip():t for c in row['clauses'] for t in c['hiTokens']}
        for text, primary, shared in (
            ('तुम्हारे', 'w4', ['w2']),
            ('गुनाह', 'w4', ['w3']),
            ('माफ़ कर देगा', 'w1', []),
        ):
            with self.subTest(ref='71:4', hindi=text):
                self.assertEqual(hindi[text]['linkId'], primary)
                self.assertEqual(hindi[text].get('sharedLinkIds', []), shared)
                self.assertEqual(hindi[text].get('sharedWordIds', []), shared)

        rows = json.loads((ROOT/'data/easy-hindi/073.json').read_text())
        row = next(row for row in rows if row['ref'] == '73:10')
        tokens = {t['id']:t for c in row['clauses'] for t in c['arTokens']}
        for word, base, context, note in (
            ('w5', 'और उन्हें छोड़ दो', 'और उनसे अलग हो जाओ', 'उनसे अलग होने का हुक्म'),
            ('w6', 'अलग होना', 'अलग होना', 'हो जाओ का हुक्म केवल उह्जुर वाली क्रिया'),
            ('w7', 'अच्छा / सुंदर', 'अच्छे ढंग से', 'व्यवहार अच्छा रहे'),
        ):
            with self.subTest(ref='73:10', word=word):
                token = tokens[word]
                self.assertEqual(token['baseMeaning'], base)
                self.assertEqual(token['contextMeaning'], context)
                self.assertIn(note, token['teacherNote'])
                self.assertEqual(token['baseMeaningScope'], 'word')
                for field in ('groupId', 'meaningScope', 'groupMeaning'):
                    self.assertNotIn(field, token)
        self.assertNotEqual(tokens['w6']['baseMeaning'], 'ढंग से')
        hindi = {t['text'].strip():t for c in row['clauses'] for t in c['hiTokens']}
        for text, primary, shared in (
            ('और उनसे', 'w5', []),
            ('अलग', 'w6', ['w5']),
            ('अच्छे ढंग से', 'w7', []),
            ('हो जाओ।', 'w5', []),
        ):
            with self.subTest(ref='73:10', hindi=text):
                self.assertEqual(hindi[text]['linkId'], primary)
                self.assertEqual(hindi[text].get('sharedLinkIds', []), shared)
                self.assertEqual(hindi[text].get('sharedWordIds', []), shared)

    def test_juz20_keeps_both_deed_conditions_and_the_observation(self):
        # The old paragraph omitted the second explicit condition in 28:84,
        # and 28:23 lost the first وجد while retaining its surrounding scene.
        pack = json.loads((ROOT/'app/src/main/assets/easy-hindi/028.json').read_text())
        self.assertIn('जो नेकी लेकर आएगा', pack['verses']['84']['fullAyahEasy'])
        self.assertIn('जो बुराई लेकर आएगा', pack['verses']['84']['fullAyahEasy'])
        self.assertIn('केवल', pack['verses']['84']['fullAyahEasy'])
        # The focused review consistently uses उसने in this narrative; the
        # explicit observation must still survive the wording change.
        self.assertIn('उसने देखा', pack['verses']['23']['fullAyahEasy'])

    def test_juz20_popups_keep_existing_teaching_explanations_after_group_splits(self):
        # Keep the original valid explanation on EVERY former group member.
        # Group boundaries may be corrected without hiding the old note on
        # any of the original tap targets. The native test verifies rendering.
        pack = json.loads((ROOT/'app/src/main/assets/easy-hindi/029.json').read_text())
        cases = [
            (3, 6, 11, ('अल्लाह पहले अनजान',)),
            (11, 1, 6, ('अल्लाह पहले अनजान', 'ईमान का दिखावा')),
            (20, 11, 13, ('मरने के बाद फिर ज़िंदा',)),
        ]
        for ayah, first, last, explanations in cases:
            for word in range(first, last + 1):
                with self.subTest(ref=f'29:{ayah}', word=word):
                    clause = next(c for c in pack['verses'][str(ayah)]['clauses']
                                  if any(link[0] <= word <= link[1] for link in c['links']))
                    link = next(link for link in clause['links'] if link[0] <= word <= link[1])
                    member = clause.get('wordMeanings', {}).get(str(word), {})
                    visible = link[3] + '\n' + member.get('teacherNote', '')
                    for explanation in explanations:
                        self.assertIn(explanation, visible)

    def test_yusuf_master_meaning_and_emphasis_have_separate_packaged_targets(self):
        pack = json.loads((ROOT/'app/src/main/assets/easy-hindi/012.json').read_text())
        clauses = pack['verses']['23']['clauses']
        clause = next(c for c in clauses if any(a <= 17 <= b for a,b,*_ in c['links']))
        links = {link[0]: link for link in clause['links']}
        self.assertEqual(links[17][:3], [17, 17, 'मेरे मालिक ने'])
        self.assertEqual(links[17][4], 'मेरा मालिक')
        self.assertIn('जिसके घर में यूसुफ़ रहते थे', links[17][3])
        self.assertEqual(links[16][:3], [16, 16, 'बेशक'])
        for owner, expected in [(16, 'बेशक'), (17, 'मेरे मालिक ने')]:
            self.assertEqual(''.join(s[1] for s in clause['hindi'] if s[0] == owner).strip(), expected)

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

class LearningMeaningRegression(unittest.TestCase):
    """Keep reviewed teaching meanings attached to their actual Arabic words.

    Structural coverage alone cannot detect a correct paragraph with an incorrect
    word popup. These cases exercise the published failures, including an honest
    phrase group when Hindi does not realize an Arabic particle independently.
    """

    COLLISIONS = (
        ('3:65', 3, 'क्यों'), ('3:70', 3, 'क्यों'), ('3:71', 3, 'क्यों'),
        ('3:98', 4, 'क्यों'), ('3:99', 4, 'क्यों'), ('4:77', 29, 'क्यों'),
        ('7:164', 5, 'क्यों'), ('9:43', 4, 'क्यों'),
        ('2:145', 30, 'तो|स्थिति'), ('4:140', 24, 'तो|स्थिति'),
        ('5:106', 49, 'तो|स्थिति'), ('5:107', 24, 'तो|स्थिति'),
        ('6:56', 17, 'तो|स्थिति'), ('7:90', 11, 'तो|स्थिति'),
        ('2:177', 6, 'की ओर'), ('5:11', 9, 'इरादा'),
        ('3:164', 2, 'एहसान|मेहरबानी'), ('6:53', 7, 'एहसान|मेहरबानी'),
        ('4:66', 2, 'कि हम'), ('9:8', 8, 'रिश्ता|नाता'),
        ('9:10', 5, 'रिश्ता|नाता'), ('4:7', 14, 'थोड़ा'),
    )
    ALIGNMENT_REFS = (
        '2:90', '2:108', '2:137', '2:235', '2:237', '3:80', '3:185',
        '4:25', '4:113', '6:157', '6:164', '7:62', '7:89',
    )
    NOTE_REFS = (
        '2:230', '2:253', '6:23', '6:82', '6:104', '7:138', '8:42',
        '8:73', '9:15', '9:27', '9:39', '9:40', '9:67', '26:20',
    )

    @classmethod
    def setUpClass(cls):
        cls.canonical = canonical_words()
        cls.sources = {}
        cls.compiled = {}
        cls.runtime = {}
        cls.exports = {}

    def source(self, ref):
        surah = int(ref.split(':')[0])
        if surah not in self.sources:
            path = ROOT / f'source-vault/easy-hindi/surah-{surah:03}.json'
            self.sources[surah] = {row['ref']: row for row in json.loads(path.read_text())}
        return self.sources[surah][ref]

    def result(self, ref):
        if ref not in self.compiled:
            row = enrich(refine(copy.deepcopy(self.source(ref))), self.canonical[ref])
            check_row(row, self.canonical)
            exported = expanded(row, self.canonical[ref])
            check_row(exported, self.canonical)
            self.compiled[ref] = (row, exported)
        return self.compiled[ref]

    def token(self, ref, position):
        return next(token for clause in self.result(ref)[1]['clauses']
                    for token in clause['arTokens'] if token['id'] == f'w{position}')

    def link(self, ref, position):
        return next(link for clause in self.result(ref)[0]['clauses']
                    for link in clause['links'] if link[0] <= position <= link[1])

    def linked_hindi(self, ref, position):
        token = self.token(ref, position)
        group = token.get('groupId', token['id'])
        return ' '.join(target['text'].strip() for clause in self.result(ref)[1]['clauses']
                        for target in clause['hiTokens']
                        if target['linkId'] == group or group in target.get('sharedLinkIds', []))

    def assert_word_or_phrase(self, ref, position, sense, partner):
        """A particle may use its own sense or a real group containing its verb."""
        token = self.token(ref, position)
        first, last, gloss, _ = self.link(ref, position)
        if first == last:
            self.assertRegex(gloss, sense)
            self.assertRegex(token['baseMeaning'], sense)
        else:
            self.assertLessEqual(first, partner)
            self.assertGreaterEqual(last, partner)
            if token.get('meaningScope') == 'word':
                self.assertEqual(token['baseMeaningScope'], 'word')
                self.assertRegex(token['contextMeaning'], sense)
                self.assertNotEqual(token['contextMeaning'], token['groupMeaning'])
            else:
                self.assertEqual(token.get('meaningScope'), 'aligned_phrase')
                self.assertEqual(token['contextMeaning'], token['groupMeaning'])
            if token['baseMeaningScope'] == 'word':
                self.assertRegex(token['baseMeaning'], sense)
            else:
                self.assertEqual(token['baseMeaningScope'], 'aligned_phrase')

    def test_reported_vowel_collisions_have_correct_word_bases(self):
        # Includes 4:7, whose bad lexical base was visible only in the export.
        for ref, position, meaning in self.COLLISIONS:
            with self.subTest(ref=ref, word=position):
                token = self.token(ref, position)
                self.assertRegex(token['baseMeaning'], meaning)
                self.assertEqual(token['baseMeaningScope'], 'word')

    def test_correct_lookalikes_and_unreviewed_forms_do_not_share_a_sense(self):
        ordinary = (
            ('لَمْ', 'नहीं'), ('لَّمْ', 'नहीं'), ('إِذَا', 'जब'),
            ('قَبْلِ', 'पहले'), ('هُمْ', 'वे'), ('مِنْ', 'से या में से'),
            ('مِّنْ', 'से या में से'), ('مَنْ', 'जो या कौन'),
            ('مَّنْ', 'जो या कौन'), ('أَنَا۠', 'मैं'),
            ('إِلَّا', 'सिवा|सिर्फ़'), ('قُلْ', 'कह दो'),
        )
        for arabic, meaning in ordinary:
            with self.subTest(arabic=arabic):
                self.assertIsNotNone(lexical(arabic))
                self.assertRegex(lexical(arabic)[0], meaning)
        for arabic in ('لم', 'هم', 'من', 'قبل', 'قِبَلَ', 'قَٰلَ', 'قُبُلٍ'):
            with self.subTest(unknown_form=arabic):
                self.assertIsNone(lexical(arabic))

    def test_direction_sense_does_not_replace_ability_in_another_ayah(self):
        self.assertRegex(self.token('2:177', 6)['baseMeaning'], 'की ओर')
        # Identical vocalization, but the idiom in 27:37 is inability to resist.
        self.assertNotRegex(self.token('27:37', 6)['baseMeaning'], 'की ओर|पहले')

    def test_equivalent_unicode_mark_order_keeps_vowels_and_shadda_distinct(self):
        # Arabic combining marks can be canonically reordered by an editor.
        # NFC/NFD equivalence must not collapse the verb manna into relative man.
        for form in ('مَنَّ', 'مَّنَّ', 'إِذًا', 'إِلًّا', 'أَنَّا'):
            with self.subTest(form=form):
                self.assertIsNotNone(lexical(form))
                self.assertEqual(lexical(form), lexical(unicodedata.normalize('NFC', form)))
                self.assertEqual(lexical(form), lexical(unicodedata.normalize('NFD', form)))
        self.assertNotEqual(lexical('مَنَّ'), lexical('مَنْ'))
        self.assertNotEqual(lexical('إِلًّا'), lexical('إِلَّا'))

    def test_historical_reply_does_not_acquire_a_hypothetical_result_note(self):
        # 26:20 answers a question about Moses' past action; its identical idhan
        # form needs a reviewed local sense rather than the usual result note.
        self.assertRegex(self.token('26:20', 3)['baseMeaning'], 'उस वक़्त|तब')
        note = self.link('26:20', 3)[3]
        self.assertRegex(note, 'मूसा.*उस समय|उस समय.*मूसा')
        self.assertNotIn('शर्त का नतीजा', note)

    def test_contextual_oath_nearness_and_condition_keep_ordinary_senses(self):
        cases = (
            ('6:23', 8, 'कसम', 'कसम'),
            ('8:42', 4, 'नज़दीक|पास', 'किनार'),
            ('8:73', 6, 'अगर न', 'शर्त'),
            ('9:39', 1, 'अगर न', 'शर्त'),
            ('9:40', 1, 'अगर न', 'शर्त'),
        )
        for ref, position, base, note in cases:
            with self.subTest(ref=ref, word=position):
                self.assertRegex(self.token(ref, position)['baseMeaning'], base)
                self.assertRegex(self.link(ref, position)[3], note)
        self.assertRegex(lexical('وَٱللَّهُ')[0], 'और अल्लाह')
        self.assertEqual(lexical('ٱلدُّنْيَا')[0], 'दुनिया')
        self.assertRegex(lexical('إِلَّا')[0], 'सिवा|सिर्फ़')

    def test_divorce_and_repentance_notes_name_the_correct_actor(self):
        first = self.link('2:230', 2)[3]
        second = self.link('2:230', 13)[3]
        self.assertNotEqual(first, second)
        self.assertRegex(first, 'पहले|तीसरी|दो तलाक़')
        self.assertRegex(second, 'दूसरे|नए')
        self.assertNotIn('तीसरी', second)
        for ref, position in (('9:15', 4), ('9:27', 2)):
            with self.subTest(ref=ref):
                note = self.link(ref, position)[3]
                self.assertIn('अल्लाह', note)
                self.assertRegex(note, 'क[़]?बूल')
                self.assertNotIn('माफी माँगना', note)

    def test_particles_do_not_claim_hindi_pronouns_or_whole_verbs(self):
        cases = (
            ('2:90', 5, 'कि', 6),
            ('2:108', 15, 'तो|बेशक', 16),
            ('2:137', 6, 'पर|में', 5),
            ('2:235', 6, 'बात|बारे|उस', 5),
            ('4:25', 10, 'तो|में से', 11),
            ('6:157', 6, 'हम पर', 5),
        )
        for ref, position, sense, partner in cases:
            with self.subTest(ref=ref, word=position):
                self.assert_word_or_phrase(ref, position, sense, partner)

    def test_verb_meaning_stays_on_the_verb_in_both_tap_directions(self):
        cases = (
            ('2:237', 24, 'छोड़ देना', 23, 'छोड़'),
            ('3:80', 8, 'हुक्म देगा', 9, 'हुक्म'),
            ('4:113', 16, 'नुकसान', 18, 'नुकसान'),
            ('6:164', 25, 'खबर देगा', 26, 'खबर'),
            ('7:62', 6, 'जानता हूँ', 9, 'जानता'),
            ('7:89', 12, 'बचा लिया', 14, 'बचा'),
        )
        for ref, verb, sense, neighbor, displaced in cases:
            with self.subTest(ref=ref, verb=verb):
                self.assertRegex(self.link(ref, verb)[2], sense)
                self.assertRegex(self.linked_hindi(ref, verb), sense)
                if self.link(ref, verb)[:2] != self.link(ref, neighbor)[:2]:
                    self.assertNotIn(displaced, self.link(ref, neighbor)[2])

    def test_reward_is_not_taught_as_the_work_itself(self):
        self.assert_word_or_phrase('3:185', 7, 'बदल|इनाम|प्रतिफल', 6)
        self.assertNotEqual(self.token('3:185', 7)['baseMeaning'], 'तुम्हारे कामों का')

    def test_existing_authored_context_notes_are_reachable_on_word_taps(self):
        cases = (
            ('2:253', 20, 'जिबरील|जिब्रील'),
            ('2:253', 21, 'जिबरील|जिब्रील'),
            ('6:82', 6, 'शिर्क|साझी'),
            ('6:104', 13, 'रसूल'),
            ('9:67', 11, 'खर्च न'),
            ('9:67', 12, 'खर्च न'),
        )
        for ref, position, explanation in cases:
            with self.subTest(ref=ref, word=position):
                # The Android reader prefers this link note over clause.note.
                self.assertRegex(self.link(ref, position)[3], explanation)
                self.assertRegex(self.token(ref, position)['teacherNote'], explanation)

    def test_hidden_summary_describes_a_worshipped_deity_not_a_worshipper(self):
        row = self.result('7:138')[0]
        for text in [row['teacherSummary']] + [c['note'] for c in row['clauses']]:
            self.assertNotIn('पूजने वाला', text)
            self.assertRegex(text, 'देवता|जिसकी.*पूजा')

    def test_plural_grammar_is_preserved_in_reader_and_word_meaning(self):
        row = self.result('6:110')[0]
        self.assertIn('भटकते हुए', row['fullAyahEasy'])
        self.assertNotIn('भटकता हुआ', row['fullAyahEasy'])
        self.assertIn('भटकते हुए', self.link('6:110', 13)[2])

    def test_fixed_source_notes_and_links_reach_both_shipped_formats(self):
        # Hashes alone can bless two mutually stale or inconsistent outputs.
        refs = {ref for ref, _, _ in self.COLLISIONS}
        refs.update(self.ALIGNMENT_REFS)
        refs.update(self.NOTE_REFS)
        refs.add('6:110')
        for ref in sorted(refs, key=lambda value: tuple(map(int, value.split(':')))):
            surah, number = map(int, ref.split(':'))
            if surah not in self.runtime:
                self.runtime[surah] = json.loads(
                    (ROOT / f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())['verses']
                self.exports[surah] = {row['ref']: row for row in json.loads(
                    (ROOT / f'data/easy-hindi/{surah:03}.json').read_text())}
            row, expected_export = self.result(ref)
            packed = self.runtime[surah][str(number)]
            with self.subTest(ref=ref):
                self.assertEqual(self.exports[surah][ref], expected_export)
                self.assertEqual(packed['fullAyahEasy'], row['fullAyahEasy'])
                self.assertEqual(len(packed['clauses']), len(row['clauses']))
                for actual_clause, source_clause in zip(packed['clauses'], row['clauses']):
                    self.assertEqual(actual_clause['hindi'], source_clause['hindi'])
                    self.assertEqual([link[:4] for link in actual_clause['links']], source_clause['links'])
                    for first, last, gloss, note, base in actual_clause['links']:
                        if first == last:
                            self.assertEqual(base, self.token(ref, first)['baseMeaning'])
                            self.assertEqual(note, self.token(ref, first)['teacherNote'])


class JuzTwentyThreeAndFourGate(unittest.TestCase):
    """Reviewed content expectations, independent of native hit-test implementation."""

    AUDIT = ROOT / 'docs/easy-hindi-reviews/juz-23-24-review'
    JUZ = (23, 24)
    BOUNDARIES = [(36, 28), (39, 32), (41, 47)]
    AYAH_TOTALS = [357, 175]

    @staticmethod
    def coordinate(ref):
        return tuple(map(int, ref.split(':')))

    @staticmethod
    def visible(character):
        return unicodedata.category(character)[0] in 'LMN'

    def test_final_juz_boundaries_and_complete_word_notes(self):
        metadata = (ROOT / 'source-vault/tanzil/quran-data.js').read_text()
        block = metadata.split('QuranData.Juz = [', 1)[1].split('];', 1)[0]
        starts = [tuple(map(int, pair)) for pair in re.findall(r'\[(\d+),\s*(\d+)\]', block)]
        self.assertEqual(starts[self.JUZ[0]-1:self.JUZ[-1]+1], self.BOUNDARIES)
        totals = []
        # Process one para and one surah at a time, including partial boundary surahs.
        for juz in self.JUZ:
            first, stop = starts[juz-1], starts[juz]
            total = 0
            last_surah = stop[0] if stop[1] > 1 else stop[0]-1
            for surah in range(first[0], last_surah+1):
                rows = json.loads((ROOT / f'source-vault/easy-hindi/surah-{surah:03}.json').read_text())
                for row in rows:
                    ref = self.coordinate(row['ref'])
                    if not first <= ref < stop:
                        continue
                    total += 1
                    for clause in row['clauses']:
                        visible_owners = set()
                        for part in clause['hindi']:
                            with self.subTest(ref=row['ref'], hindi=part[1]):
                                if any(map(self.visible, part[1])):
                                    self.assertNotEqual(part[0], 0, 'Meaningful Hindi has no reviewed Arabic owner')
                                    visible_owners.add(part[0])
                                    if len(part) == 3:
                                        visible_owners.update(part[2])
                        for first_word, last_word, *_ in clause['links']:
                            self.assertIn(first_word, visible_owners, (row['ref'], first_word))
                            if first_word == last_word:
                                continue
                            for word in range(first_word, last_word + 1):
                                with self.subTest(ref=row['ref'], word=word):
                                    sense = row.get('wordMeanings', {}).get(str(word), {})
                                    for key in ('baseMeaning', 'contextMeaning', 'teacherNote'):
                                        self.assertTrue(sense.get(key, '').strip(), key)
            totals.append(total)
        self.assertEqual(totals, self.AYAH_TOTALS)

    def test_final_juz_independently_reviewed_literal_selections(self):
        cases = json.loads((self.AUDIT / 'literal-cases.json').read_text())
        self.assertTrue(cases)
        cache = {}
        for case in cases:
            surah, number = self.coordinate(case['ref'])
            if surah not in cache:
                cache = {surah: json.loads((ROOT / f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())['verses']}
            row = cache[surah][str(number)]
            text = row['fullAyahEasy']
            expected = set()
            for piece in case['pieces']:
                anchor, fragment = piece['anchor'], piece['text']
                self.assertEqual(text.count(anchor), 1, (case, 'anchor must identify one occurrence'))
                self.assertEqual(anchor.count(fragment), 1, (case, 'fragment must identify one occurrence'))
                start = text.index(anchor) + anchor.index(fragment)
                expected.update(i for i in range(start, start + len(fragment)) if self.visible(text[i]))
            actual = set()
            offset = 0
            reconstructed = []
            for clause in row['clauses']:
                if reconstructed:
                    offset += 1
                groups = {link[0]: set(range(link[0], link[1] + 1)) for link in clause['links']}
                for part in clause['hindi']:
                    owners = set(groups.get(part[0], set()))
                    for shared in part[2] if len(part) == 3 else []:
                        owners.update(groups[shared])
                    if case['word'] in owners:
                        actual.update(offset+i for i, char in enumerate(part[1]) if self.visible(char))
                    offset += len(part[1])
                reconstructed.append(''.join(part[1] for part in clause['hindi']))
            with self.subTest(ref=case['ref'], word=case['word']):
                self.assertEqual(' '.join(reconstructed), text)
                self.assertEqual(actual, expected)

    def test_final_juz_reviewed_meanings_reach_runtime_and_export(self):
        self.assert_meaning_cases('note-cases.json')

    def assert_meaning_cases(self, name, base_only=False):
        cases = json.loads((self.AUDIT / name).read_text())
        self.assertTrue(cases)
        for case in cases:
            surah, number = self.coordinate(case['ref'])
            pack = json.loads((ROOT / f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())
            export = json.loads((ROOT / f'data/easy-hindi/{surah:03}.json').read_text())
            row = pack['verses'][str(number)]
            candidates = [(c, l) for c in row['clauses'] for l in c['links']
                          if l[0] <= case['word'] <= l[1]]
            self.assertEqual(len(candidates), 1)
            clause, link = candidates[0]
            if link[0] == link[1]:
                actual = {'baseMeaning':link[4], 'contextMeaning':link[2], 'teacherNote':link[3]}
            else:
                actual = clause['wordMeanings'][str(case['word'])]
            exported = next(r for r in export if r['ref'] == case['ref'])
            token = next(t for c in exported['clauses'] for t in c['arTokens'] if t['id'] == f'w{case["word"]}')
            with self.subTest(ref=case['ref'], word=case['word']):
                self.assertEqual(actual['baseMeaning'], case['base'])
                if not base_only or 'context' in case:
                    self.assertEqual(actual['contextMeaning'], case['context'])
                if not base_only or 'noteContains' in case:
                    self.assertIn(case['noteContains'], actual['teacherNote'])
                for key in ('baseMeaning', 'contextMeaning', 'teacherNote'):
                    self.assertEqual(actual[key], token[key])

    def test_final_juz_independently_reviewed_reverse_owners(self):
        # Shared highlight membership does not establish the primary Arabic word
        # selected by a Hindi touch. These targets are separately authored.
        cases = json.loads((self.AUDIT / 'reverse-cases.json').read_text())
        self.assertTrue(cases)
        opening = json.loads((ROOT / 'app/src/main/assets/fatiha-hindi.json').read_text())
        opening_text = ''.join(part[1] for clause in opening['verses']['1']
                               for part in clause['hindi'])
        cache = {}
        for case in cases:
            surah, number = self.coordinate(case['ref'])
            if surah not in cache:
                cache = {surah: json.loads((ROOT / f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())['verses']}
            row = cache[surah][str(number)]
            full = row['fullAyahEasy']
            anchor, fragment = case['anchor'], case['text']
            self.assertEqual(full.count(anchor), 1, (case, 'unique anchor'))
            # The reader prefixes Bismillah in the same TextView as the first ayah.
            # A body-only unique phrase can therefore still identify two tap targets.
            rendered = opening_text + '\n\n' + full if number == 1 and surah not in (1, 9) else full
            self.assertEqual(rendered.count(anchor), 1,
                             (case, 'unique anchor including opening Bismillah'))
            self.assertEqual(sum(''.join(part[1] for part in clause['hindi']).count(anchor)
                                 for clause in row['clauses']), 1,
                             (case, 'anchor survives expanded clause separators'))
            self.assertEqual(anchor.count(fragment), 1, (case, 'unique fragment'))
            start = full.index(anchor) + anchor.index(fragment)
            wanted = {i for i in range(start, start + len(fragment)) if self.visible(full[i])}
            self.assertTrue(wanted, case)
            owners = {}
            offset = 0
            for ci, clause in enumerate(row['clauses']):
                if ci:
                    offset += 1
                for part in clause['hindi']:
                    for i, char in enumerate(part[1]):
                        if self.visible(char):
                            owners[offset + i] = part[0]
                    offset += len(part[1])
            with self.subTest(ref=case['ref'], word=case['word'], text=fragment):
                self.assertEqual({owners[i] for i in wanted}, {case['word']})


    def test_every_reviewed_popup_matches_its_exported_word_meaning(self):
        # A singleton editorial context used to reach the export while the
        # Android popup still showed a stale link gloss. Check all reviewed words.
        for juz in self.JUZ:
            first, stop = self.BOUNDARIES[juz-self.JUZ[0]:juz-self.JUZ[0]+2]
            last_surah = stop[0] if stop[1] > 1 else stop[0]-1
            for surah in range(first[0], last_surah+1):
                pack = json.loads((ROOT / f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())['verses']
                export = json.loads((ROOT / f'data/easy-hindi/{surah:03}.json').read_text())
                for row in export:
                    if not first <= self.coordinate(row['ref']) < stop:
                        continue
                    runtime = pack[row['ref'].split(':')[1]]
                    exported = {int(token['id'][1:]): token for clause in row['clauses']
                                for token in clause['arTokens']}
                    for clause in runtime['clauses']:
                        for start, end, context, note, base in clause['links']:
                            for word in range(start, end+1):
                                actual = ({'baseMeaning': base, 'contextMeaning': context, 'teacherNote': note}
                                          if start == end else clause['wordMeanings'][str(word)])
                                with self.subTest(ref=row['ref'], word=word):
                                    for key in ('baseMeaning', 'contextMeaning', 'teacherNote'):
                                        self.assertTrue(actual[key].strip(), key)
                                        self.assertEqual(actual[key], exported[word][key], key)


class JuzTwentyFiveAndSixGate(JuzTwentyThreeAndFourGate):
    AUDIT = ROOT / 'docs/easy-hindi-reviews/juz-25-26-review'
    JUZ = (25, 26)
    BOUNDARIES = [(41, 47), (46, 1), (51, 31)]
    AYAH_TOTALS = [246, 195]

    def test_reviewed_literal_base_meanings_reach_the_reader(self):
        self.assert_meaning_cases('base-cases.json', base_only=True)



class JuzTwentyNineAndThirtyGate(JuzTwentyThreeAndFourGate):
    AUDIT = ROOT / 'docs/easy-hindi-reviews/juz-29-30-review'
    JUZ = (29, 30)
    BOUNDARIES = [(67, 1), (78, 1), (115, 1)]
    AYAH_TOTALS = [431, 564]


class JuzTwentySevenAndEightGate(JuzTwentyThreeAndFourGate):
    AUDIT = ROOT / 'docs/easy-hindi-reviews/juz-27-28-focused-audit-2026-12-06'
    JUZ = (27, 28)
    BOUNDARIES = [(51, 31), (58, 1), (67, 1)]
    AYAH_TOTALS = [399, 137]
    BODY_TOTALS = [2528, 2618]
    OPENING_TOTALS = [24, 36]

    def test_final_reviewed_fixture_scope_and_counts(self):
        # Keep the recovered independent review cases in the release gate.
        for name, count in (('literal-cases.json', 1784),
                            ('note-cases.json', 941),
                            ('reverse-cases.json', 1421)):
            cases = json.loads((self.AUDIT / name).read_text())
            self.assertEqual(len(cases), count, name)
            for case in cases:
                self.assertTrue(self.BOUNDARIES[0] <= self.coordinate(case['ref']) < self.BOUNDARIES[-1],
                                (name, case['ref']))

    def test_every_reviewed_source_word_matches_runtime_and_export(self):
        # A matching runtime/export pair can still be stale against the reviewed
        # source. Rebuild each individual row in memory, then compare every word
        # and Hindi owner in all three representations. Keep only one para's
        # canonical words and one surah's source/runtime/export in memory.
        for index, juz in enumerate(self.JUZ):
            first, stop = self.BOUNDARIES[index:index+2]
            canonical = {}
            opening_count = 0
            with (ROOT / 'source-vault/tanzil/quran-uthmani.txt').open() as handle:
                for line in handle:
                    if not re.match(r'^\d+\|\d+\|', line):
                        continue
                    surah, number, arabic = line.rstrip('\n').split('|', 2)
                    coordinate = (int(surah), int(number))
                    if coordinate < first:
                        continue
                    if coordinate >= stop:
                        break
                    words = [match.group() for match in re.finditer(r'\S+', arabic)
                             if any('\u0621' <= character <= '\u064a' or character == 'ٱ'
                                    for character in match.group())]
                    if coordinate[1] == 1 and coordinate[0] not in (1, 9):
                        opening_count += 4
                        words = words[4:]
                    canonical[f'{surah}:{number}'] = words
            self.assertEqual(len(canonical), self.AYAH_TOTALS[index], juz)
            self.assertEqual(sum(map(len, canonical.values())), self.BODY_TOTALS[index], juz)
            self.assertEqual(opening_count, self.OPENING_TOTALS[index], juz)
            seen = set()
            checked_words = 0
            last_surah = stop[0] if stop[1] > 1 else stop[0]-1
            for surah in range(first[0], last_surah+1):
                sources = json.loads((ROOT / f'source-vault/easy-hindi/surah-{surah:03}.json').read_text())
                runtime = json.loads((ROOT / f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())['verses']
                exported = {row['ref']: row for row in json.loads(
                    (ROOT / f'data/easy-hindi/{surah:03}.json').read_text())}
                for authored in sources:
                    ref = authored['ref']
                    if not first <= self.coordinate(ref) < stop:
                        continue
                    self.assertNotIn(ref, seen, 'Duplicate reviewed source row')
                    seen.add(ref)
                    words = canonical[ref]
                    row = enrich(refine(copy.deepcopy(authored)), words)
                    expected_export = expanded(row, words)
                    packed = runtime[ref.split(':')[1]]
                    with self.subTest(ref=ref):
                        self.assertEqual(exported[ref], expected_export,
                                         'The export must include the latest source text, links and word notes')
                        self.assertEqual(packed['fullAyahEasy'], row['fullAyahEasy'])
                        self.assertEqual(packed['teacherSummary'], row['teacherSummary'])
                        self.assertEqual(packed['wordCount'], len(words))
                        self.assertEqual(len(packed['clauses']), len(row['clauses']))
                    tokens = {int(token['id'][1:]): token for clause in expected_export['clauses']
                              for token in clause['arTokens']}
                    positions = []
                    for actual_clause, source_clause in zip(packed['clauses'], row['clauses']):
                        with self.subTest(ref=ref, first=source_clause['startWord']):
                            self.assertEqual(actual_clause['hindi'], source_clause['hindi'])
                            self.assertEqual(actual_clause['connector'], source_clause['connector'])
                            self.assertEqual(actual_clause['note'], source_clause['note'])
                            self.assertEqual([link[:4] for link in actual_clause['links']], source_clause['links'])
                        for start, end, context, note, base in actual_clause['links']:
                            for word in range(start, end+1):
                                positions.append(word)
                                actual = ({'baseMeaning': base, 'contextMeaning': context, 'teacherNote': note}
                                          if start == end else actual_clause['wordMeanings'][str(word)])
                                with self.subTest(ref=ref, word=word):
                                    self.assertEqual(tokens[word]['text'], words[word-1])
                                    for key in ('baseMeaning', 'contextMeaning', 'teacherNote'):
                                        self.assertTrue(actual[key].strip(), key)
                                        self.assertEqual(actual[key], tokens[word][key], key)
                    self.assertEqual(positions, list(range(1, len(words)+1)), ref)
                    checked_words += len(positions)
            self.assertEqual(seen, set(canonical), 'Every ayah of the para must be compared')
            self.assertEqual(checked_words, self.BODY_TOTALS[index], juz)


if __name__ == '__main__':
    unittest.main()
