#!/usr/bin/env python3
"""Preflight literal anchors against the production expanded passage text.

This checks only that independently authored text locators are unambiguous.
It neither generates semantic expectations nor checks actual Android selection.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
fixture = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('phrase-oracles.json')
data = json.loads(fixture.read_text())
runtime = {}
errors = []
piece_count = 0
for case in data['cases']:
    surah, ayah = map(int, case['ref'].split(':'))
    if surah not in runtime:
        runtime[surah] = json.loads((ROOT / f'app/src/main/assets/easy-hindi/{surah:03}.json').read_text())['verses']
    # LinkedAyahTranslation.renderTranslation(true) inserts two newlines
    # between passages after the initial Arabic tap.
    hindi = '\n\n'.join(''.join(segment[1] for segment in clause['hindi'])
                        for clause in runtime[surah][str(ayah)]['clauses'])
    for piece in case['pieces']:
        piece_count += 1
        anchor = piece.get('anchor', piece['text'])
        if hindi.count(anchor) != 1 or anchor.count(piece['text']) != 1:
            errors.append({'ref': case['ref'], 'position': case['position'],
                           'piece': piece, 'expandedAnchorCount': hindi.count(anchor),
                           'textWithinAnchorCount': anchor.count(piece['text'])})
result = {'fixture': fixture.name, 'cases': len(data['cases']),
          'pieces': piece_count, 'invalidAnchors': errors,
          'method': 'Independent literal text locators checked against actual compiled expanded passage separators; no expected selected characters derived.'}
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
if errors:
    raise SystemExit(1)
