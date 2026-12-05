#!/usr/bin/env python3
"""Verify complete review coverage, final row hashes, old note visibility and tested inputs."""
import hashlib
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from validate_easy_hindi import canonical_words, read_rows

def digest(row):
    return hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()

def main():
    arabic = canonical_words(ROOT)
    rows = {}
    for surah in range(8, 30):
        for row in read_rows(ROOT/f'source-vault/easy-hindi/surah-{surah:03d}.json'):
            if (8,41) <= tuple(map(int,row['ref'].split(':'))) <= (29,45):
                rows[row['ref']] = row
    log = json.loads((HERE/'reading-log.json').read_text())
    read = [a for batch in log['batches'] for a in batch['ayahs']]
    assert [a['ref'] for a in read] == list(rows), 'Missing, duplicated or out-of-order review receipt'
    assert len(read) == 2185
    assert sum(a['wordCount'] for a in read) == 28532
    for a in read:
        assert a['wordCount'] == len(arabic[a['ref']]), a['ref']
        assert a['finalSha256'] == digest(rows[a['ref']]), a['ref']
    packs = {s:json.loads((ROOT/f'app/src/main/assets/easy-hindi/{s:03d}.json').read_text())
             for s in range(8,30)}
    old_notes = json.loads((HERE/'baseline-notes.json').read_text())
    targets = 0
    for record in old_notes:
        s,a = map(int,record['ref'].split(':'))
        clauses = packs[s]['verses'][str(a)]['clauses']
        for w in record['words']:
            c = next(c for c in clauses if any(l[0] <= w <= l[1] for l in c['links']))
            l = next(l for l in c['links'] if l[0] <= w <= l[1])
            visible = l[3] + '\n' + c.get('wordMeanings',{}).get(str(w),{}).get('teacherNote','')
            assert record['note'] in visible, (record['ref'], w, 'Old authored note hidden')
            targets += 1
    evidence = json.loads((HERE/'native-verification.json').read_text())
    for name, expected in evidence['repositoryFileSha256'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == expected, name
    print(f'PASS: {len(read)} ordered reading receipts, 28532 Arabic body words; '
          f'{len(old_notes)} original authored notes on {targets} tap targets; exact tested-file hashes')

if __name__ == '__main__':
    main()
