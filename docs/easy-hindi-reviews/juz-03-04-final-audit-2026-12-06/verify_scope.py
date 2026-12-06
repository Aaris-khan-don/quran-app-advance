#!/usr/bin/env python3
"""Independent integrity/scope evidence; linguistic readings are logged separately."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from validate_easy_hindi import canonical_words, check_row


def load(path):
    return json.loads(path.read_text())


def in_scope(ref):
    return (2, 253) <= tuple(map(int, ref.split(':'))) <= (4, 23)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest = load(WORK / 'baseline-manifest.json')
    base = manifest['starting_commit']
    canonical = canonical_words(ROOT)
    for rel, sha in manifest['fixed_sources'].items():
        assert digest(ROOT / rel) == sha, ('reference-source modified', rel)
    stats = {3: Counter(), 4: Counter()}
    changes = []
    scoped_rows = []
    final_hashes = {}
    spelling = ('इबराहीम','खुद','सफेद','गलत','मकसद','बाकी','खर्च','नुकसान',
                'कर्ज़','खराब','करीब','खुशी','बेफिक्री','फिज़ूल','गरीब','काफी',
                'फायदे','बागों','दाखिल','खिलाफ','कब्ज़े','नफरत')
    for surah in (2, 3, 4):
        rel = f'source-vault/easy-hindi/surah-{surah:03}.json'
        rows = load(ROOT / rel)
        old = json.loads(subprocess.check_output(['git','show',f'{base}:{rel}'],cwd=ROOT,text=True))
        assert [r['ref'] for r in rows] == [r['ref'] for r in old]
        exported = {r['ref']:r for r in load(ROOT / f'data/easy-hindi/{surah:03}.json')}
        runtime = load(ROOT / f'app/src/main/assets/easy-hindi/{surah:03}.json')['verses']
        for before, row in zip(old, rows):
            if not in_scope(row['ref']):
                assert before == row, ('out-of-scope edit', row['ref'])
                continue
            ref = row['ref']
            para = 3 if tuple(map(int,ref.split(':'))) <= (3,92) else 4
            st = stats[para]
            st['ayahs'] += 1
            if before != row:
                changes.append({'ref':ref, 'readingTextChanged':before['fullAyahEasy'] != row['fullAyahEasy'],
                                'summaryChanged':before['teacherSummary'] != row['teacherSummary']})
            check_row(row, canonical)
            out = exported[ref]
            check_row(out, canonical)
            run = runtime[ref.split(':')[1]]
            assert row['fullAyahEasy'] == out['fullAyahEasy'] == run['fullAyahEasy']
            assert row['teacherSummary'] == out['teacherSummary'] == run['teacherSummary']
            assert out['fullAyahEasy'] == ' '.join(c['clauseHindi'] for c in out['clauses'])
            assert out['fullAyahEasy'] == ' '.join(''.join(h[1] for h in c['hindi']) for c in run['clauses'])
            assert '  ' not in out['fullAyahEasy'], ref
            assert len(out['clauses']) == len(run['clauses'])
            st['sourceClauses'] += len(row['clauses'])
            st['runtimeClauses'] += len(out['clauses'])
            tokens = [t for c in out['clauses'] for t in c['arTokens']]
            assert [t['id'] for t in tokens] == [f'w{i}' for i in range(1,len(canonical[ref])+1)]
            assert [t['text'] for t in tokens] == canonical[ref]
            st['arabicBodyWords'] += len(tokens)
            for ec, rc in zip(out['clauses'], run['clauses']):
                links = {i:l for l in rc['links'] for i in range(l[0],l[1]+1)}
                for token in ec['arTokens']:
                    pos = int(token['id'][1:])
                    link = links[pos]
                    custom = rc.get('wordMeanings',{}).get(str(pos),{})
                    assert token['contextMeaning'] == custom.get('contextMeaning',link[2]), (ref,pos,'context parity')
                    assert token['teacherNote'] == custom.get('teacherNote',link[3]), (ref,pos,'note parity')
                    if link[0] == link[1]:
                        assert token['baseMeaning'] == link[4], (ref,pos,'base parity')
                    elif custom.get('baseMeaning'):
                        assert token['baseMeaning'] == custom['baseMeaning'], (ref,pos,'member base parity')
                    if token.get('groupId'):
                        assert token['groupMeaning'] == link[2]
                for token in ec['hiTokens']:
                    if token['linkId'] is None:
                        st['neutralSpans'] += 1
                        if any(ch.isalpha() for ch in token['text']):
                            st['neutralSpansWithLetters'] += 1
            for form in spelling:
                assert form not in row['fullAyahEasy'], (ref,'reading orthography',form)
            scoped_rows.append(row)
        for f in (rel,f'data/easy-hindi/{surah:03}.json',f'app/src/main/assets/easy-hindi/{surah:03}.json'):
            final_hashes[f] = digest(ROOT/f)
    assert len(scoped_rows) == 257
    result = {
        'baselineCommit':base,
        'scope':{'firstRef':'2:253','lastRef':'4:23'},
        'paras':{str(p):dict(s) for p,s in stats.items()},
        'arabicUnchanged':True,
        'referenceTranslationsUnchanged':True,
        'outOfScopeAyahEdits':0,
        'sourceRuntimeExportTextMismatches':0,
        'runtimeExportContextAndNoteMismatches':0,
        'missingOrDuplicateArabicWords':0,
        'changedAyahCount':len(changes),
        'changes':changes,
        'finalFilesSha256':final_hashes,
        'linguisticReviewEvidence':'para3-reading-receipts.json and para4-reading-receipts.json; not inferred from this structural check'
    }
    (WORK/'integrity-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('changes','finalFilesSha256')},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
