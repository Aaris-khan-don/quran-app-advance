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
from pathlib import Path
from validate_easy_hindi import COUNTS, canonical_words, check_row, read_rows

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'source-vault/easy-hindi'
ASSETS = ROOT / 'app/src/main/assets/easy-hindi'
EXPORT = ROOT / 'data/easy-hindi'
PALETTE = ('#23785D', '#91661F', '#476B9F', '#865B83', '#A25048', '#597D3E')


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
                token = {
                    'id': f'w{position}', 'text': arabic[position - 1],
                    'baseMeaning': custom.get('baseMeaning', gloss),
                    'contextMeaning': custom.get('contextMeaning', gloss),
                    'teacherNote': note, 'color': color
                }
                if first != last:
                    # A phrase meaning belongs to the group, not to each Arabic word alone.
                    token['groupId'] = group_id
                    token['meaningScope'] = 'word' if custom else 'aligned_phrase'
                item['arTokens'].append(token)
        for first, fragment in clause['hindi']:
            if first:
                group_id, color, word_ids = groups[first]
                target = {'text': fragment, 'linkId': group_id, 'color': color}
                if len(word_ids) > 1:
                    target['wordIds'] = word_ids
            else:
                target = {'text': fragment, 'linkId': None, 'color': None}
            item['hiTokens'].append(target)
        out['clauses'].append(item)
    return out


def main():
    canonical = canonical_words(ROOT)
    staged = []
    manifest = {
        'schema': 1, 'editionId': 'aaris_easy_hindi', 'version': '1.0.0',
        'title': 'आसान हिंदी · Aaris', 'language': 'hi', 'ayahCount': 1473,
        'newAyahCount': 1466, 'surahRange': [1, 10],
        'reviewStatus': 'AI_AUTHORED_SOURCE_COMPARED; HUMAN_SCHOLAR_REVIEW_NOT_PERFORMED',
        'arabicSource': 'https://tanzil.net/',
        'comparisonSources': ['Tanzil ur.jalandhry', 'QuranEnc hindi_omari', 'QuranEnc english_saheeh'],
        'surahs': [],
        'fatihaSha256': hashlib.sha256((ROOT/'app/src/main/assets/fatiha-hindi.json').read_bytes()).hexdigest()
    }
    for surah in range(2, 11):
        path = SOURCE / f'surah-{surah:03d}.json'
        rows = read_rows(path)
        expected = [f'{surah}:{number}' for number in range(1, COUNTS[surah] + 1)]
        if [row.get('ref') for row in rows] != expected:
            raise ValueError(f'{path}: complete, ordered Quran coordinates required')
        runtime = {'format': 2, 'surah': surah, 'verses': {}}
        export = []
        groups = 0
        for row in rows:
            stats = check_row(row, canonical)
            groups += stats['groups']
            number = row['ref'].split(':')[1]
            runtime['verses'][number] = {
                'fullAyahEasy': row['fullAyahEasy'],
                'teacherSummary': row['teacherSummary'],
                'wordCount': len(canonical[row['ref']]),
                'clauses': [{key: c[key] for key in ('links', 'hindi', 'note', 'connector')}
                            for c in row['clauses']]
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
    # No output is promoted until all nine surahs pass, preventing a partial default pack.
    for path, data in staged:
        atomic_write(path, data)
    atomic_write(ASSETS/'manifest.json', encode(manifest))
    atomic_write(EXPORT/'manifest.json', encode(manifest))
    print('PASS: 1,466 authored ayahs + 7 existing Fatiha ayahs; complete offline Hindi layer')


if __name__ == '__main__':
    main()
