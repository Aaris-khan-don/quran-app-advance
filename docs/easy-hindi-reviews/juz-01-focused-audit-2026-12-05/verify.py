#!/usr/bin/env python3
"""Verify the recorded Para 1 snapshot, coverage and preserved reading prose.

Hashes reproduce the reviewed bytes; they do not independently establish meaning.
Run from any directory in the exact audited checkout.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    verification = json.loads((HERE / 'verification.json').read_text())
    for path, expected in verification['fileHashes'].items():
        assert digest(ROOT / path) == expected, path
    reading = json.loads((HERE / 'reading-log.json').read_text())
    expected_refs = [f'1:{n}' for n in range(1, 8)] + [f'2:{n}' for n in range(1, 142)]
    assert [r['ref'] for r in reading] == expected_refs
    assert sum(r['wordCount'] for r in reading) == 2522
    current = {}
    for surah in [1, 2]:
        for row in json.loads((ROOT / f'data/easy-hindi/{surah:03d}.json').read_text()):
            current[row['ref']] = row
    for receipt in reading:
        row = current[receipt['ref']]
        encoded = json.dumps(row, ensure_ascii=False, separators=(',', ':')).encode()
        assert hashlib.sha256(encoded).hexdigest() == receipt['reviewedExportSha256'], row['ref']
    corrections = json.loads((HERE / 'corrections.json').read_text())
    assert len(corrections) == 50
    for change in corrections:
        before, after = change['before'], change['after']
        assert before['fullAyahEasy'] == after['fullAyahEasy'], change['ref']
        assert before['teacherSummary'] == after['teacherSummary'], change['ref']
        assert [c['clauseHindi'] for c in before['clauses']] == [c['clauseHindi'] for c in after['clauses']]
        assert after['fullAyahEasy'] == current[change['ref']]['fullAyahEasy']
    print('PASS: 148 reading receipts, 2,522 body words, 50 corrected ayahs; recorded bytes and original prose match.')


if __name__ == '__main__':
    main()
