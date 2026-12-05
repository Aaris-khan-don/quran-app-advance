#!/usr/bin/env python3
"""Apply only explicit, independently reviewed span repairs to unchanged Hindi.

The JSON decisions contain literal old/new fragments, never inferred alignments.
Each decision is checked against the recorded main commit. The complete sentence
and every unaffected row must remain identical. Run from any directory.
"""
import copy
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '9d4d14ec4e645fd2a61eac58c441443a153f8c07'
sys.path.insert(0, str(ROOT / 'tools'))
from validate_easy_hindi import canonical_words, check_row


def main():
    decisions = json.loads((HERE / 'lead-approved-changes.json').read_text())
    canonical = canonical_words(ROOT)
    grouped = {}
    for decision in decisions:
        s, a = map(int, decision['ref'].split(':'))
        assert (9, 93) <= (s, a) <= (29, 45), decision['ref']
        grouped.setdefault(s, []).append(decision)
    changed = []
    for surah, changes in grouped.items():
        path = ROOT / f'source-vault/easy-hindi/surah-{surah:03d}.json'
        relative = path.relative_to(ROOT).as_posix()
        original = json.loads(subprocess.check_output(['git', 'show', BASE + ':' + relative], cwd=ROOT))
        rows = copy.deepcopy(original)
        by_ref = {r['ref']: r for r in rows}
        for decision in changes:
            row = by_ref[decision['ref']]
            clause = row['clauses'][decision['clauseIndex']]
            if edit := decision.get('replaceClause'):
                assert clause == edit['before'], (decision['ref'], 'Clause snapshot differs')
                assert edit['before']['clauseHindi'] == edit['after']['clauseHindi'], decision['ref']
                assert ''.join(p[1] for p in edit['before']['hindi']) == ''.join(p[1] for p in edit['after']['hindi']), decision['ref']
                clause = copy.deepcopy(edit['after'])
                row['clauses'][decision['clauseIndex']] = clause
            if edit := decision.get('replaceLinks'):
                n = len(edit['before'])
                matches = [i for i in range(len(clause['links']) - n + 1)
                           if clause['links'][i:i+n] == edit['before']]
                assert len(matches) == 1, (decision['ref'], edit, matches)
                assert edit['before'][0][0] == edit['after'][0][0], edit
                assert edit['before'][-1][1] == edit['after'][-1][1], edit
                i = matches[0]
                clause['links'][i:i+n] = copy.deepcopy(edit['after'])
            for edit in decision.get('links', []):
                matches = [i for i, link in enumerate(clause['links']) if link == edit['before']]
                assert len(matches) == 1, (decision['ref'], edit, matches)
                first, last = edit['before'][:2]
                assert edit['after'][0][0] == first and edit['after'][-1][1] == last, edit
                i = matches[0]
                clause['links'][i:i+1] = copy.deepcopy(edit['after'])
            for edit in decision.get('segments', []):
                matches = [i for i, part in enumerate(clause['hindi']) if part == edit['before']]
                assert len(matches) == 1, (decision['ref'], edit, matches)
                assert edit['before'][1] == ''.join(p[1] for p in edit['after']), edit
                i = matches[0]
                clause['hindi'][i:i+1] = copy.deepcopy(edit['after'])
            for position, gloss in decision.get('glosses', {}).items():
                link = next(link for link in clause['links'] if link[0] == int(position))
                link[2] = gloss
            for position, note in decision.get('linkNotes', {}).items():
                link = next(link for link in clause['links'] if link[0] == int(position))
                link[3:] = [note]
            for position, fields in decision.get('wordMeanings', {}).items():
                row.setdefault('wordMeanings', {}).setdefault(position, {}).update(fields)
            if edit := decision.get('rowNotes'):
                if edit.get('teacherSummary'):
                    assert row['teacherSummary'] == edit['before'], decision['ref']
                    row['teacherSummary'] = edit['after']
                for index in edit.get('clauses', []):
                    assert row['clauses'][index]['note'] == edit['before'], decision['ref']
                    row['clauses'][index]['note'] = edit['after']
        for before, after in zip(original, rows):
            assert before['fullAyahEasy'] == after['fullAyahEasy'], before['ref']
            assert [c['clauseHindi'] for c in before['clauses']] == [c['clauseHindi'] for c in after['clauses']], before['ref']
            check_row(after, canonical)
            if before != after:
                changed.append(after['ref'])
        path.write_text('[\n' + ',\n'.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in rows) + '\n]\n')
    print(f'Applied {len(decisions)} explicit decisions in {len(changed)} ayahs; every Hindi sentence preserved.')


if __name__ == '__main__':
    main()
