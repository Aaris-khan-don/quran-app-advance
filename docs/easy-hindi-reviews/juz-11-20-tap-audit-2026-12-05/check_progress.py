#!/usr/bin/env python3
"""Report real review receipts and prove source preservation against main.

This checks coverage and immutable text, not semantic correctness. Only the two
auditors' sequential receipts count as review; proposed edits, inventories and
administrative summaries do not create coverage.
"""
import collections
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '9d4d14ec4e645fd2a61eac58c441443a153f8c07'
sys.path.insert(0, str(ROOT / 'tools'))
from validate_easy_hindi import canonical_words


def coordinate(ref):
    return tuple(map(int, ref.split(':')))


def main():
    words = canonical_words(ROOT)
    scope = [ref for ref in words if (9, 93) <= coordinate(ref) <= (29, 45)]
    assert len(scope) == 2058
    assert sum(len(words[ref]) for ref in scope) == 26143
    reviewed = {}
    for role in ('phrase-review', 'tap-review'):
        receipts = sorted(path for path in (HERE / role).glob('*.json')
                          if re.match(r'^\d{3}-\d{3}-\d{3}', path.name))
        refs = [ref for path in receipts
                for ref in json.loads(path.read_text()).get('reviewedRefs', [])]
        duplicates = [ref for ref, count in collections.Counter(refs).items() if count != 1]
        assert not duplicates, (role, duplicates)
        assert set(refs) <= set(scope), (role, 'Out-of-scope receipt')
        refs = sorted(refs, key=coordinate)
        assert refs == scope[:len(refs)], (role, 'Gap in sequential coverage')
        reviewed[role] = dict(ayahs=len(refs), bodyWords=sum(len(words[r]) for r in refs),
                              duplicates=0, contiguousFromStart=True,
                              lastRef=refs[-1] if refs else None,
                              receipts=[path.name for path in receipts])
    decisions = json.loads((HERE / 'lead-approved-changes.json').read_text())
    approved_refs = {decision['ref'] for decision in decisions}
    changed, checked = [], 0
    for path in sorted((ROOT / 'source-vault/easy-hindi').glob('surah-*.json')):
        relative = path.relative_to(ROOT).as_posix()
        original = json.loads(subprocess.check_output(['git', 'show', BASE + ':' + relative], cwd=ROOT))
        current = json.loads(path.read_text())
        assert [row['ref'] for row in original] == [row['ref'] for row in current], relative
        for before, after in zip(original, current):
            ref = before['ref']
            assert before['fullAyahEasy'] == after['fullAyahEasy'], (ref, 'Hindi sentence changed')
            assert [c['clauseHindi'] for c in before['clauses']] == [c['clauseHindi'] for c in after['clauses']], (ref, 'Hindi clause changed')
            if before != after:
                assert ref in scope, (ref, 'Out-of-scope source change')
                assert ref in approved_refs, (ref, 'Unrecorded source change')
                changed.append(ref)
            checked += 1
    assert set(changed) == approved_refs, 'A recorded decision has no current source change'
    result = dict(status='IN_PROGRESS', baseCommit=BASE,
                  scope=dict(first=scope[0], last=scope[-1], ayahs=len(scope), bodyWords=26143),
                  reviews=reviewed, mainMerged=False,
                  leadApprovedDecisions=len(decisions), changedAyahs=len(changed),
                  preservation=dict(sourceAyahsCompared=checked, hindiSentencesChanged=0,
                                    hindiClausesChanged=0, outOfScopeSourceRowsChanged=0),
                  verification='Coverage and source preservation only; completion requires all semantic receipts, final native validation, and successful CI.')
    (HERE / 'progress.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
