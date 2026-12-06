#!/usr/bin/env python3
"""Compile authored Hindi and reviewed alignment spans; never manufacture alignments.

The source vault holds the editable, original Hindi layer. Every runtime paragraph is
reconstructed from its linked spans and checked against canonical Arabic word positions.
The expanded export preserves many-to-many groups explicitly instead of inventing one-word
equivalences where the two languages need a phrase.
"""
from __future__ import annotations
import hashlib
import json
import copy
from pathlib import Path
from validate_easy_hindi import (COUNTS, SURAHS, AUTHORED_SURAHS, AYAH_COUNT,
                                 AUTHORED_AYAH_COUNT, canonical_words, check_row, read_rows)
from easy_hindi_notes import enrich, lexical
from easy_hindi_clauses import refine

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'source-vault/easy-hindi'
ASSETS = ROOT / 'app/src/main/assets/easy-hindi'
EXPORT = ROOT / 'data/easy-hindi'
PALETTE = ('#23785D', '#91661F', '#476B9F', '#865B83', '#A25048', '#597D3E')
FATIHA_SUMMARIES = (
    'अल्लाह के नाम से शुरुआत है। वह बहुत मेहरबान, बहुत रहम करने वाला है।',
    'सारी तारीफ़ अल्लाह के लिए है। वही सारे जहानों का रब है।',
    'अल्लाह की मेहरबानी और उसके रहम की याद दिलाई गई है।',
    'हिसाब के दिन का मालिक अल्लाह है।',
    'हम सिर्फ़ अल्लाह की इबादत करते हैं और उसी से मदद माँगते हैं।',
    'यह अल्लाह से सही रास्ता दिखाने की दुआ है।',
    'हम उन लोगों की राह माँगते हैं जिन्हें अल्लाह ने नेमतें दीं। उसकी नाराज़गी और भटकाव से बचना चाहते हैं।'
)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8')


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_bytes(data)
    temporary.replace(path)


def expanded(row, arabic):
    out = {key: row[key] for key in ('ref', 'fullAyahEasy', 'teacherSummary')}
    out['clauses'] = []
    surah, ayah = row['ref'].split(':')
    for index, clause in enumerate(row['clauses'], 1):
        item = {
            'clauseId': f'{surah}_{ayah}_{index}',
            'connector': clause.get('connector'),
            'startWord': clause['startWord'], 'endWord': clause['endWord'],
            'clauseHindi': clause['clauseHindi'], 'arTokens': [], 'hiTokens': []
        }
        groups = {}
        for first, last, gloss, *notes in clause['links']:
            group_id = f'w{first}' if first == last else f'g{first}_{last}'
            color = PALETTE[(first - 1) % len(PALETTE)]
            word_ids = [f'w{position}' for position in range(first, last + 1)]
            groups[first] = (group_id, color, word_ids)
            for position in range(first, last + 1):
                custom = row.get('wordMeanings', {}).get(str(position), {})
                note = custom.get('teacherNote') or (notes[0] if notes else clause['note'])
                known = lexical(arabic[position - 1])
                token = {
                    'id': f'w{position}', 'text': arabic[position - 1],
                    'baseMeaning': custom.get('baseMeaning', known[0] if known else gloss),
                    'baseMeaningScope': 'word' if custom.get('baseMeaning') or known or first == last else 'aligned_phrase',
                    'baseMeaningSource': ('editorial' if custom.get('baseMeaning') else
                                          'lexicon' if known else
                                          'local_context' if first == last else 'aligned_phrase'),
                    'contextMeaning': custom.get('contextMeaning', gloss),
                    'teacherNote': note, 'color': color
                }
                if first != last:
                    # A phrase meaning belongs to the group, not to each Arabic word alone.
                    token['groupId'] = group_id
                    token['meaningScope'] = 'word' if custom.get('contextMeaning') else 'aligned_phrase'
                    token['groupMeaning'] = gloss
                item['arTokens'].append(token)
        for segment in clause['hindi']:
            first, fragment = segment[:2]
            if first:
                group_id, color, word_ids = groups[first]
                target = {'text': fragment, 'linkId': group_id, 'color': color}
                if len(word_ids) > 1:
                    target['wordIds'] = word_ids
                if len(segment) == 3:
                    target['sharedLinkIds'] = [groups[owner][0] for owner in segment[2]]
                    target['sharedWordIds'] = [word for owner in segment[2] for word in groups[owner][2]]
            else:
                target = {'text': fragment, 'linkId': None, 'color': None}
            item['hiTokens'].append(target)
        out['clauses'].append(item)
    return out


def fatiha_export(canonical):
    """Export the existing accepted Fatiha text without rewriting its runtime asset."""
    data = json.loads((ROOT/'app/src/main/assets/fatiha-hindi.json').read_text())
    exported = []
    for number in range(1, 8):
        clauses = copy.deepcopy(data['verses'][str(number)])
        for clause in clauses:
            clause['startWord'] = clause['links'][0][0]
            clause['endWord'] = clause['links'][-1][1]
            clause['clauseHindi'] = ''.join(segment[1] for segment in clause['hindi'])
            clause.setdefault('connector', None)
        row = {'ref': f'1:{number}', 'teacherSummary': FATIHA_SUMMARIES[number-1],
               'fullAyahEasy': ' '.join(c['clauseHindi'] for c in clauses), 'clauses': clauses}
        # Fatiha is authored directly in the compact runtime format. Its fifth
        # link field is the reviewed base meaning, just as in the other surahs.
        # Carry it into the expanded export before enrichment removes compact
        # fields; otherwise the export silently substitutes a generic lexicon.
        word_meanings = {}
        for clause in clauses:
            word_meanings.update(copy.deepcopy(clause.get('wordMeanings', {})))
            for link in clause['links']:
                if link[0] == link[1] and len(link) >= 5:
                    word_meanings.setdefault(str(link[0]), {})['baseMeaning'] = link[4]
        if word_meanings:
            row['wordMeanings'] = word_meanings
        enrich(row, canonical[row['ref']])
        check_row(row, canonical)
        item = expanded(row, canonical[row['ref']])
        check_row(item, canonical)
        exported.append(item)
    return encode(exported)


def runtime_clause(clause, word_meanings, arabic):
    compact = {key: clause[key] for key in ('hindi', 'note', 'connector')}
    compact['links'] = []
    grouped_meanings = {}
    for first, last, gloss, note in clause['links']:
        if first == last:
            known = lexical(arabic[first - 1])
            custom = word_meanings.get(str(first), {})
            base = custom.get('baseMeaning', known[0] if known else gloss)
        else:
            base = gloss
            for position in range(first, last + 1):
                key = str(position)
                if key in word_meanings:
                    grouped_meanings[key] = word_meanings[key]
        compact['links'].append([first, last, gloss, note, base])
    if grouped_meanings:
        compact['wordMeanings'] = grouped_meanings
    return compact


def main():
    canonical = canonical_words(ROOT)
    staged = []
    manifest = {
        'schema': 1, 'editionId': 'aaris_easy_hindi', 'version': '1.3.28',
        'title': 'आसान हिंदी · Aaris', 'language': 'hi', 'ayahCount': AYAH_COUNT,
        'newAyahCount': AUTHORED_AYAH_COUNT, 'surahRange': [SURAHS[0], SURAHS[-1]],
        'reviewStatus': 'AI_AUTHORED_SOURCE_COMPARED; BASELINE_INDEPENDENT_AI_REVIEW_COMPLETED; JUZ_10_20_PARALLEL_SOURCE_REVIEW_COMPLETED; JUZ_01_10_WORD_NOTE_FIXES_INDEPENDENT_AI_REVIEW_COMPLETED; JUZ_20_30_FULL_WORD_AND_NOTE_REVIEW_COMPLETED; JUZ_10_20_FULL_SINGLE_AGENT_WORD_TAP_REVIEW_COMPLETED; JUZ_01_FULL_SINGLE_AGENT_WORD_TAP_REVIEW_COMPLETED; JUZ_03_PARALLEL_SOURCE_REVIEW_COMPLETED; JUZ_04_PARALLEL_SOURCE_REVIEW_COMPLETED; JUZ_05_PARALLEL_SOURCE_REVIEW_COMPLETED; JUZ_06_PARALLEL_SOURCE_REVIEW_COMPLETED; JUZ_07_FULL_SINGLE_AGENT_WORD_TAP_REVIEW_COMPLETED; JUZ_08_FULL_SINGLE_AGENT_WORD_TAP_REVIEW_COMPLETED; SURAH_31_FULL_WORD_TAP_REVIEW_COMPLETED; SURAH_32_FULL_WORD_TAP_REVIEW_COMPLETED; JUZ_13_14_FOCUSED_READER_REVIEW_COMPLETED; JUZ_15_16_FOCUSED_READER_REVIEW_COMPLETED; JUZ_17_20_FOCUSED_READER_REVIEW_COMPLETED; JUZ_25_26_FOCUSED_READER_REVIEW_COMPLETED; JUZ_27_28_FOCUSED_READER_REVIEW_COMPLETED; JUZ_29_30_FOCUSED_READER_REVIEW_COMPLETED; JUZ_01_02_THREE_FINAL_READS_AND_FULL_NATIVE_REGRESSIONS_COMPLETED; JUZ_03_04_FIVE_ITERATIVE_CONTENT_READS_AND_NATIVE_REGRESSIONS_COMPLETED; JUZ_05_FIVE_ITERATIVE_CONTENT_READS_AND_NATIVE_REGRESSIONS_COMPLETED; JUZ_05_TWO_COMPLETE_AI_READS_AND_INDEPENDENT_WORD_NOTE_RECHECK_COMPLETED; HUMAN_SCHOLAR_REVIEW_NOT_PERFORMED',
        'latestAudit': {
            'date': '2026-12-06', 'juzRange': [5, 5],
            'status': 'COMPLETED',
            'firstRef': '4:24', 'lastRef': '4:147', 'ayahCount': 124,
            'wordCount': 2579, 'openingWordCount': 0, 'runtimeClauseCount': 366,
            'method': 'TWO_COMPLETE_SEQUENTIAL_AI_READS_WITH_CORRECTIONS_AND_INDEPENDENT_DELTA_RECHECK',
            'completeReadPassesPerPara': 2,
            'recoveredReportFindingsResolvedOrClarified': 40,
            'additionalSourceAyahsCorrected': 62,
            'additionalWordCardsCorrected': 104,
            'additionalFullHindiParagraphsCorrected': 24,
            'additionalSummariesCorrected': 2,
            'independentReviewOfLatestChanges': True,
            'humanScholarReviewPerformed': False,
            'report': 'docs/easy-hindi-reviews/juz-05-hindi-reread-2026-12-06/README.md'
        },
        'priorFinalJuzFiveRereadAudit': {
            'date': '2026-12-06', 'juzRange': [5, 5],
            'status': 'COMPLETED',
            'firstRef': '4:24', 'lastRef': '4:147', 'ayahCount': 124,
            'wordCount': 2579, 'openingWordCount': 0, 'runtimeClauseCount': 366,
            'method': 'THREE_COMPLETE_REREADS_WITH_INDEPENDENT_WORD_CARD_AND_ALIGNMENT_REVIEW',
            'completeReadPassesPerPara': 3,
            'additionalSourceAyahsCorrected': 13,
            'additionalWordCardsCorrected': 23,
            'additionalConditionalOwnersCorrected': 6,
            'explicitGroupedMemberMeanings': 219,
            'independentReviewOfLatestChanges': True,
            'report': 'docs/easy-hindi-reviews/juz-05-final-audit-2026-12-06/merge-review.md'
        },
        'priorFinalJuzFiveAudit': {
            'date': '2026-12-06', 'juzRange': [5, 5],
            'status': 'COMPLETED',
            'firstRef': '4:24', 'lastRef': '4:147', 'ayahCount': 124,
            'wordCount': 2579, 'openingWordCount': 0, 'runtimeClauseCount': 366,
            'method': 'FIVE_ITERATIVE_COMPLETE_CONTENT_READS_WITH_FIXES_AND_FULL_NATIVE_READER_REGRESSIONS',
            'completeReadPassesPerPara': 5,
            'historicalReportFindingsResolved': 64,
            'explicitGroupedMemberMeanings': 219,
            'independentReviewOfLatestChanges': True,
            'report': 'docs/easy-hindi-reviews/juz-05-final-audit-2026-12-06/README.md'
        },
        'priorFinalJuzThreeFourAudit': {
            'date': '2026-12-06', 'juzRange': [3, 4],
            'status': 'COMPLETED',
            'firstRef': '2:253', 'lastRef': '4:23', 'ayahCount': 257,
            'wordCount': 5128, 'openingWordCount': 8, 'runtimeClauseCount': 797,
            'method': 'FIVE_ITERATIVE_COMPLETE_CONTENT_READS_WITH_FIXES_AND_FULL_NATIVE_READER_REGRESSIONS',
            'completeReadPassesPerPara': 5,
            'report': 'docs/easy-hindi-reviews/juz-03-04-final-audit-2026-12-06/README.md'
        },
        'priorFinalJuzOneTwoAudit': {
            'date': '2026-12-06', 'juzRange': [1, 2],
            'status': 'COMPLETED',
            'firstRef': '1:1', 'lastRef': '2:252', 'ayahCount': 259,
            'wordCount': 5101, 'openingWordCount': 4,
            'method': 'THREE_COMPLETE_FINAL_CONTENT_READS_AND_FULL_NATIVE_READER_REGRESSION_SUITE',
            'completeFinalReadPassesPerPara': 3, 'nativeRegressionMethodCount': 98,
            'report': 'docs/easy-hindi-reviews/juz-01-02-final-audit-2026-12-06/README.md'
        },
        'priorFocusedJuzTwentyNineThirtyAudit': {
            'date': '2026-12-06', 'juzRange': [29, 30],
            'firstRef': '67:1', 'lastRef': '114:6', 'ayahCount': 995,
            'wordCount': 4969, 'openingWordCount': 192,
            'method': 'SOURCE_AND_INDEPENDENT_REVIEW_WITH_BIDIRECTIONAL_NATIVE_ANDROID_TAPS',
            'report': 'docs/easy-hindi-reviews/juz-29-30-review/README.md'
        },
        'priorFocusedJuzTwentySevenTwentyEightAudit': {
            'date': '2026-12-06', 'juzRange': [27, 28],
            'firstRef': '51:31', 'lastRef': '66:12', 'ayahCount': 536,
            'wordCount': 5146, 'openingWordCount': 60,
            'method': 'CONTINUED_VERSE_AND_WORD_REVIEW_WITH_INPUT_HASH_CONTINUITY_AND_BIDIRECTIONAL_NATIVE_ANDROID_TAPS',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Tanzil ur.jalandhry',
                                  'Archived QuranEnc Hindi Al-Omari and English Saheeh',
                                  'Quranic Arabic Corpus and original Arabic tafsir (targeted checks)'],
            'independentReviewOfLatestChanges': True,
            'report': 'docs/easy-hindi-reviews/juz-27-28-focused-audit-2026-12-06/README.md'
        },
        'priorFocusedJuzTwentyFiveTwentySixAudit': {
            'date': '2026-12-06', 'juzRange': [25, 26],
            'firstRef': '41:47', 'lastRef': '51:30', 'ayahCount': 441,
            'wordCount': 5280, 'openingWordCount': 40,
            'method': 'PARA_BY_PARA_VERSE_AND_WORD_REVIEW_WITH_BIDIRECTIONAL_NATIVE_ANDROID_TAPS',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Tanzil ur.jalandhry',
                                  'Archived QuranEnc Hindi Al-Omari and English Saheeh',
                                  'Quranic Arabic Corpus and original Arabic tafsir (targeted checks)'],
            'independentReviewOfLatestChanges': True,
            'report': 'docs/easy-hindi-reviews/juz-25-26-review/README.md'
        },
        'priorFocusedJuzSeventeenTwentyAudit': {
            'date': '2026-12-06', 'juzRange': [17, 20],
            'firstRef': '21:1', 'lastRef': '29:45', 'ayahCount': 902,
            'wordCount': 10249, 'openingWordCount': 36,
            'method': 'PARA_BY_PARA_VERSE_AND_WORD_REVIEW_WITH_BIDIRECTIONAL_NATIVE_ANDROID_TAPS',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Tanzil ur.jalandhry',
                                  'Archived QuranEnc Hindi Al-Omari and English Saheeh',
                                  'Quranic Arabic Corpus, Ibn Kathir and Al-Tabari (targeted checks)'],
            'independentReviewOfLatestChanges': True,
            'report': 'docs/easy-hindi-reviews/juz-17-20-focused-audit.md'
        },
        'priorFocusedJuzTwentyOneTwentyTwoAudit': {
            'date': '2026-12-06', 'juzRange': [21, 22],
            'firstRef': '29:46', 'lastRef': '36:27', 'ayahCount': 347,
            'wordCount': 5220, 'openingWordCount': 28,
            'method': 'VERSE_REVIEW_AND_BIDIRECTIONAL_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1'],
            'independentReviewOfLatestChanges': False,
            'report': 'docs/easy-hindi.md'
        },
        'priorFocusedJuzFifteenSixteenAudit': {
            'date': '2026-12-05', 'juzRange': [15, 16],
            'firstRef': '17:1', 'lastRef': '20:135', 'ayahCount': 454,
            'wordCount': 5431, 'openingWordCount': 16,
            'method': 'VERSE_REVIEW_AND_BIDIRECTIONAL_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Quranic Arabic Corpus (selected words)'],
            'independentReviewOfLatestChanges': False,
            'report': 'docs/easy-hindi-reviews/juz-15-16-focused-audit.md'
        },
        'priorFocusedJuzThirteenFourteenAudit': {
            'date': '2026-12-05', 'juzRange': [13, 14],
            'firstRef': '12:53', 'lastRef': '16:128', 'ayahCount': 381,
            'wordCount': 5113, 'openingWordCount': 16,
            'method': 'VERSE_REVIEW_AND_BIDIRECTIONAL_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Tanzil ur.jalandhry (selected passages)', 'Quranic Arabic Corpus (targeted checks)'],
            'independentReviewOfLatestChanges': False,
            'report': 'docs/easy-hindi-reviews/juz-13-14-focused-audit.md'
        },
        'priorFocusedSurahThirtyTwoAudit': {
            'date': '2026-12-05', 'juzRange': [21, 21], 'surahRange': [32, 32],
            'firstRef': '32:1', 'lastRef': '32:30', 'ayahCount': 30,
            'wordCount': 372, 'openingWordCount': 4,
            'method': 'SINGLE_AGENT_ARABIC_AND_AARIS_HINDI_REVIEW_WITH_COMPLETE_GROUP_MEMBER_MEANINGS_AND_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Quran.com word-by-word Hindi/English data snapshot', 'QuranEnc hindi_omari', 'QuranEnc english_saheeh', 'Quranic Arabic Corpus: targeted grammar checks'],
            'independentReviewOfLatestChanges': False,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/surah-032-as-sajdah-focused-audit-2026-12-05.md'
        },
        'priorFocusedSurahThirtyOneAudit': {
            'date': '2026-12-05', 'juzRange': [21, 21], 'surahRange': [31, 31],
            'firstRef': '31:1', 'lastRef': '31:34', 'ayahCount': 34,
            'wordCount': 546, 'openingWordCount': 4,
            'method': 'SINGLE_AGENT_ARABIC_AND_AARIS_HINDI_REVIEW_WITH_COMPLETE_GROUP_MEMBER_MEANINGS_AND_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Quran.com word-by-word Hindi/English data snapshot', 'QuranEnc hindi_omari', 'QuranEnc english_saheeh'],
            'independentReviewOfLatestChanges': False,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/surah-031-luqman-focused-audit-2026-12-05.md'
        },
        'priorFocusedJuzElevenTwelveAudit': {
            'date': '2026-12-05', 'juzRange': [11, 12],
            'firstRef': '9:93', 'lastRef': '12:52', 'ayahCount': 321,
            'wordCount': 5350, 'openingWordCount': 12,
            'method': 'SINGLE_AGENT_VERSE_AND_WORD_ALIGNMENT_REVIEW',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'QuranEnc hindi_omari and english_saheeh for selected passages'],
            'independentReviewOfLatestChanges': False,
            'report': 'docs/easy-hindi-reviews/juz-11-12-focused-audit.md'
        },
        'priorFocusedJuzEightAudit': {
            'date': '2026-12-05', 'juzRange': [8, 8],
            'firstRef': '6:111', 'lastRef': '7:87', 'ayahCount': 142,
            'wordCount': 2566, 'openingWordCount': 4,
            'method': 'SINGLE_AGENT_ARABIC_AND_AARIS_HINDI_REVIEW_WITH_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Tanzil ur.jalandhry and QuranEnc english_saheeh for selected passages'],
            'independentReviewOfLatestChanges': False,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/juz-08-focused-audit.md'
        },
        'priorFocusedJuzSevenAudit': {
            'date': '2026-12-05', 'juzRange': [7, 7],
            'firstRef': '5:82', 'lastRef': '6:110', 'ayahCount': 149,
            'wordCount': 2774, 'openingWordCount': 4,
            'method': 'SINGLE_AGENT_ARABIC_AND_AARIS_HINDI_REVIEW_WITH_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1'],
            'independentReviewOfLatestChanges': False,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/juz-07-focused-audit.md'
        },
        'priorFocusedJuzSixAudit': {
            'date': '2026-12-05', 'juzRange': [6, 6],
            'firstRef': '4:148', 'lastRef': '5:81', 'ayahCount': 110,
            'wordCount': 2503, 'openingWordCount': 4,
            'method': 'PARALLEL_SOURCE_REVIEW_AND_INTEGRATION_WITH_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Tanzil ur.jalandhry', 'QuranEnc hindi_omari', 'QuranEnc english_saheeh', 'Quranic Arabic Corpus: targeted morphology checks'],
            'independentReviewOfLatestChanges': True,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/juz-06-focused-audit-2026-12-05/README.md'
        },
        'priorFocusedJuzFiveAudit': {
            'date': '2026-12-05', 'juzRange': [5, 5],
            'firstRef': '4:24', 'lastRef': '4:147', 'ayahCount': 124,
            'wordCount': 2579, 'openingWordCount': 0,
            'method': 'PARALLEL_SOURCE_REVIEW_AND_INTEGRATION_WITH_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'QuranEnc hindi_omari', 'QuranEnc english_saheeh', 'Quranic Arabic Corpus: targeted morphology checks'],
            'independentReviewOfLatestChanges': True,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/juz-05-focused-audit-2026-12-05/README.md'
        },
        'priorFocusedJuzFourAudit': {
            'date': '2026-12-05', 'juzRange': [4, 4],
            'firstRef': '3:93', 'lastRef': '4:23', 'ayahCount': 131,
            'wordCount': 2506, 'openingWordCount': 4,
            'method': 'PARALLEL_SOURCE_REVIEW_AND_INTEGRATION_WITH_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'QuranEnc hindi_omari', 'QuranEnc english_saheeh', 'Quranic Arabic Corpus: targeted morphology checks'],
            'independentReviewOfLatestChanges': True,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/juz-04-focused-audit-2026-12-05/README.md'
        },
        'priorFocusedJuzThreeAudit': {
            'date': '2026-12-05', 'juzRange': [3, 3],
            'firstRef': '2:253', 'lastRef': '3:92', 'ayahCount': 126,
            'wordCount': 2622, 'openingWordCount': 4,
            'method': 'PARALLEL_SOURCE_REVIEW_AND_INTEGRATION_WITH_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'QuranEnc hindi_omari', 'QuranEnc english_saheeh', 'Quranic Arabic Corpus: targeted morphology checks'],
            'independentReviewOfLatestChanges': True,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/juz-03-focused-audit-2026-12-05/README.md'
        },
        'priorFocusedJuzOneAudit': {
            'date': '2026-12-05', 'juzRange': [1, 1],
            'firstRef': '1:1', 'lastRef': '2:141', 'ayahCount': 148,
            'wordCount': 2522, 'openingWordCount': 4,
            'method': 'SINGLE_AGENT_SEQUENTIAL_EVERY_AYAH_AND_WORD_ARABIC_AARIS_HINDI_REVIEW_WITH_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Quranic Arabic Corpus: targeted grammar checks at 2:60:25, 2:96:16 and 2:100:2'],
            'independentReviewOfLatestChanges': False,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/juz-01-focused-audit-2026-12-05/README.md'
        },
        'previousAudit': {
            'date': '2026-12-05', 'juzRange': [10, 20],
            'firstRef': '8:41', 'lastRef': '29:45', 'ayahCount': 2185,
            'wordCount': 28532, 'openingWordCount': 80,
            'method': 'SINGLE_AGENT_SEQUENTIAL_EVERY_AYAH_AND_WORD_ARABIC_JALANDHARI_REVIEW_WITH_NATIVE_ANDROID_TAP_VERIFICATION',
            'comparisonSources': ['Tanzil Uthmani 1.1', 'Tanzil ur.jalandhry'],
            'independentReviewOfLatestChanges': False,
            'fullReauditThisPass': True,
            'report': 'docs/easy-hindi-reviews/juz-10-20-tap-audit-2026-12-05/README.md'
        },
        'priorJuzTwentyToThirtyAudit': {
            'date': '2026-12-04', 'juzRange': [20, 30],
            'firstRef': '27:56', 'lastRef': '114:6', 'ayahCount': 3022,
            'wordCount': 28317,
            'method': 'FULL_AYAH_BY_AYAH_TANZIL_ARABIC_AND_JALANDHARI_COMPARISON_WITH_WORDS_SUMMARIES_AND_NOTES; INDEPENDENT_REVIEW_OF_CORRECTIONS',
            'comparisonSource': 'Tanzil ur.jalandhry',
            'independentReviewOfLatestChanges': True,
            'report': 'docs/easy-hindi-reviews/juz-20-30-audit-2026-12-04.md'
        },
        'earlierAudits': [{'date': '2026-12-04', 'juzRange': [1, 10], 'firstRef': '1:1', 'lastRef': '9:92', 'ayahCount': 1327, 'method': 'REPRODUCED_REPORTED_WORD_NOTE_ERRORS_WITH_ARABIC_AND_JALANDHARI_COMPARISON', 'priorFullSourceAuditReused': True, 'integratedOnCommit': 'e2940a19a4b04b2dc343b2677f2713822379ef50', 'fullReauditThisPass': False, 'independentReviewOfLatestChanges': True, 'comparisonSources': ['Tanzil Uthmani 1.1', 'Tanzil ur.jalandhry'], 'reportedVisibleIssueAyahs': 42, 'sharedLexiconChangedWordPositions': 68, 'sharedLexiconAdditionalPositionsReviewed': 46, 'report': 'docs/easy-hindi-reviews/juz-01-10-word-notes-fix-2026-12-04.md'}, {'date': '2026-12-04', 'juzRange': [10, 20], 'firstRef': '8:41', 'lastRef': '29:45', 'ayahCount': 2185, 'method': 'FULL_AYAH_BY_AYAH_TANZIL_ARABIC_AND_JALANDHARI_COMPARISON_WITH_TARGETED_WORD_REVIEW', 'comparisonSource': 'Tanzil ur.jalandhry', 'independentReviewOfLatestChanges': False, 'report': 'docs/easy-hindi-reviews/juz-10-20-audit-2026-12-04.md'}],
        'arabicSource': 'https://tanzil.net/',
        'comparisonSources': ['Tanzil ur.jalandhry', 'QuranEnc hindi_omari', 'QuranEnc english_saheeh'],
        'surahs': [],
        'fatihaSha256': hashlib.sha256((ROOT/'app/src/main/assets/fatiha-hindi.json').read_bytes()).hexdigest()
    }
    fatiha = fatiha_export(canonical)
    staged.append((EXPORT/'001.json', fatiha))
    manifest['fatihaExportSha256'] = hashlib.sha256(fatiha).hexdigest()
    for surah in AUTHORED_SURAHS:
        path = SOURCE / f'surah-{surah:03d}.json'
        rows = read_rows(path)
        expected = [f'{surah}:{number}' for number in range(1, COUNTS[surah] + 1)]
        if [row.get('ref') for row in rows] != expected:
            raise ValueError(f'{path}: complete, ordered Quran coordinates required')
        runtime = {'format': 2, 'surah': surah, 'verses': {}}
        export = []
        groups = 0
        for authored in rows:
            row = enrich(refine(copy.deepcopy(authored)), canonical[authored['ref']])
            stats = check_row(row, canonical)
            groups += stats['groups']
            number = row['ref'].split(':')[1]
            runtime['verses'][number] = {
                'fullAyahEasy': row['fullAyahEasy'],
                'teacherSummary': row['teacherSummary'],
                'wordCount': len(canonical[row['ref']]),
                'clauses': [runtime_clause(clause, row.get('wordMeanings', {}), canonical[row['ref']])
                            for clause in row['clauses']]
            }
            item = expanded(row, canonical[row['ref']])
            check_row(item, canonical)
            export.append(item)
        data = encode(runtime)
        manifest['surahs'].append({'surah': surah, 'ayahCount': len(rows),
                                   'wordCount': sum(len(canonical[row['ref']]) for row in rows),
                                   'alignmentGroups': groups,
                                   'sha256': hashlib.sha256(data).hexdigest(),
                                   'sourceSha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        staged.append((ASSETS/f'{surah:03d}.json', data))
        staged.append((EXPORT/f'{surah:03d}.json', encode(export)))
    manifest['newWordCount'] = sum(row['wordCount'] for row in manifest['surahs'])
    manifest['wordCount'] = manifest['newWordCount'] + sum(len(canonical[f'1:{a}']) for a in range(1,8))
    # No output is promoted until all authored surahs pass, preventing a partial default pack.
    for path, data in staged:
        atomic_write(path, data)
    atomic_write(ASSETS/'manifest.json', encode(manifest))
    atomic_write(EXPORT/'manifest.json', encode(manifest))
    attribution = (ROOT/'source-vault/tanzil/quran-uthmani.txt').read_text().split('# PLEASE DO NOT REMOVE OR CHANGE THIS COPYRIGHT BLOCK')[1:]
    notice = ('Arabic Quran text: Tanzil Uthmani 1.1, https://tanzil.net/; CC BY 3.0.\n'
              'Arabic spelling is preserved verbatim; only verse/word segmentation changes.\n'
              'Easy Hindi is an independent Aaris reading layer, not a Jalandhari edition.\n'
              'AI authored and source compared. The base edition was independently AI reviewed.\n'
              'Juz 20-30 were fully compared with canonical Arabic and Jalandhari Urdu, including word meanings and notes.\n'
              'Juz 10-20 were rechecked word by word by a single AI assistant against Arabic and Jalandhari Urdu.\n'
              'The latest tap, meaning and note corrections have repeatable native Android verification.\n'
              'Human scholarly review has not been performed.\n')
    if attribution:
        notice += '\n# PLEASE DO NOT REMOVE OR CHANGE THIS COPYRIGHT BLOCK' + attribution[0]
    atomic_write(EXPORT/'ATTRIBUTION.txt', notice.encode('utf-8'))
    print(f'PASS: {AUTHORED_AYAH_COUNT:,} authored ayahs + {COUNTS[1]} existing Fatiha ayahs; complete offline Hindi layer')


if __name__ == '__main__':
    main()
