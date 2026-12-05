#!/usr/bin/env python3
"""Check Para 6's scope, reviewed selections and reproducible content receipts.

Read-only. The literal expectations come from the semantic review; byte hashes
and agreement between generated files do not establish translation accuracy.
"""
from __future__ import annotations

import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

REVIEW_BASE = '95b67fef0f83d72e354d18587353e4b4fa6b6454'
BASE = 'be03e5016c0f2157ac2596124aa7330d54e8510e'
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCOPE = tuple([f'4:{n}' for n in range(148, 177)] + [f'5:{n}' for n in range(1, 82)])
SOURCE = 'source-vault/easy-hindi'
RUNTIME = 'app/src/main/assets/easy-hindi'
EXPORT = 'data/easy-hindi'

# Reuse the preceding audit's format decoder, not its expected selections.
spec = importlib.util.spec_from_file_location(
    'selection_decoder', HERE.parent / 'juz-03-focused-audit-2026-12-05/verify.py')
decoder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decoder)
require = decoder.require
selections = decoder.selections
meaning_chars = decoder.meaning_chars


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args], stderr=subprocess.PIPE)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def row_sha(row):
    return sha(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode())


def old_bytes(path, commit=BASE):
    return git('show', f'{commit}:{path}')


def changed_selections(before, after):
    """Translate old character positions across prose edits before comparing."""
    old_text, old_sets = selections(before)
    new_text, new_sets = selections(after)
    remap = {}
    for match in difflib.SequenceMatcher(None, old_text, new_text, autojunk=False).get_matching_blocks():
        remap.update((match.a + i, match.b + i) for i in range(match.size))
    return {word for word, chars in old_sets.items()
            if any(i not in remap for i in chars)
            or {remap[i] for i in chars if i in remap} != new_sets[word]}


def main():
    require(git('rev-parse', f'{BASE}^{{commit}}').decode().strip() == BASE,
            'Pinned baseline commit is not available')
    verification = json.loads((HERE / 'verification.json').read_text())
    require(verification['baselineCommit'] == REVIEW_BASE
            and verification['integrationBaseCommit'] == BASE,
            'Semantic review and integration baselines differ from the pinned commits')
    cases = json.loads((HERE / 'literal-cases.json').read_text())
    receipt = json.loads((HERE / 'reading-log.json').read_text())
    corrections = json.loads((HERE / 'corrections.json').read_text())
    require([row['ref'] for row in receipt['ayahs']] == list(SCOPE),
            'Review receipts must cover all 110 ayahs exactly once in order')
    reviewed = {row['ref']: row for row in receipt['ayahs']}

    protected = (SOURCE, RUNTIME, EXPORT, 'source-vault/tanzil',
                 'source-vault/translations', 'source-vault/data-quran')
    tracked = set(git('ls-tree', '-rz', '--name-only', BASE, '--', *protected)
                  .decode().rstrip('\0').split('\0'))
    present = {str(p.relative_to(ROOT)) for directory in protected
               for p in (ROOT / directory).rglob('*') if p.is_file()}
    require(tracked == present, 'Source and generated file inventory changed')
    mutable = {f'{SOURCE}/surah-{s:03}.json' for s in (4, 5)}
    mutable |= {f'{directory}/{s:03}.json' for directory in (RUNTIME, EXPORT) for s in (4, 5)}
    mutable |= {f'{directory}/manifest.json' for directory in (RUNTIME, EXPORT)}
    for path in sorted(tracked - mutable):
        require((ROOT / path).read_bytes() == old_bytes(path), f'Out-of-scope bytes changed: {path}')
    for path in ('app/src/main/assets/fatiha-hindi.json', 'app/src/main/assets/fonts/AmiriQuran.ttf'):
        require((ROOT / path).read_bytes() == old_bytes(path), f'Preserved input changed: {path}')

    sys.path.insert(0, str(ROOT / 'tools'))
    from validate_easy_hindi import canonical_words
    canonical = canonical_words(ROOT)
    require(len(SCOPE) == 110 and sum(len(canonical[r]) for r in SCOPE) == 2503,
            'Para 6 canonical coverage differs')
    current, previous, changed = {}, {}, {}
    for layer, directory in (('source', SOURCE), ('runtime', RUNTIME), ('expanded', EXPORT)):
        current[layer], previous[layer], changed[layer] = {}, {}, []
        for surah in (4, 5):
            filename = f'surah-{surah:03}.json' if layer == 'source' else f'{surah:03}.json'
            path = f'{directory}/{filename}'
            old = decoder.row_index(json.loads(old_bytes(path)), surah, layer == 'runtime')
            new = decoder.row_index(json.loads((ROOT / path).read_bytes()), surah, layer == 'runtime')
            initial = decoder.row_index(json.loads(old_bytes(path, REVIEW_BASE)), surah,
                                        layer == 'runtime')
            require(list(old) == list(new), f'{path}: coordinates or order changed')
            for ref, row in new.items():
                if ref not in SCOPE:
                    require(row == old[ref], f'Out-of-scope ayah changed: {layer} {ref}')
                else:
                    require(old[ref] == initial[ref],
                            f'Para 6 baseline changed during integration: {layer} {ref}')
                    if row != old[ref]:
                        changed[layer].append(ref)
            current[layer].update(new)
            previous[layer].update(old)

    changed_targets, prose_changes, summary_changes = set(), [], []
    for ref in SCOPE:
        source, runtime, expanded = (current[layer][ref] for layer in ('source', 'runtime', 'expanded'))
        decoded = [selections(source), selections(runtime), selections(expanded, True)]
        require(decoded[0] == decoded[1] == decoded[2], f'{ref}: selection layers differ')
        require(source['teacherSummary'] == runtime['teacherSummary'] == expanded['teacherSummary'],
                f'{ref}: teacher summaries differ between layers')
        require(runtime['wordCount'] == len(canonical[ref]) == len(decoded[0][1]),
                f'{ref}: Arabic word count differs')
        tokens = [t for c in expanded['clauses'] for t in c['arTokens']]
        require([(t['id'], t['text']) for t in tokens] ==
                [(f'w{i}', word) for i, word in enumerate(canonical[ref], 1)],
                f'{ref}: Arabic text or word numbering changed')
        changed_targets.update((ref, w) for w in changed_selections(previous['source'][ref], source))
        if source['fullAyahEasy'] != previous['source'][ref]['fullAyahEasy']:
            prose_changes.append(ref)
        if source['teacherSummary'] != previous['source'][ref]['teacherSummary']:
            summary_changes.append(ref)
        for layer in ('source', 'runtime', 'expanded'):
            require(reviewed[ref][f'{layer}Sha256'] == row_sha(current[layer][ref]),
                    f'{ref}: stale {layer} review receipt')
        require(reviewed[ref]['baselineSourceSha256'] == row_sha(previous['source'][ref]),
                f'{ref}: stale baseline receipt')

    covered = set()
    for case in cases:
        ref, word = f"{case['surah']}:{case['ayah']}", case['word']
        require(ref in SCOPE and (ref, word) not in covered, f'Invalid or duplicate case: {ref}:{word}')
        covered.add((ref, word))
        text, owners = selections(current['source'][ref])
        require(word in owners and case['pieces'], f'{ref}:{word}: missing word or empty literal expectation')
        expected = set()
        for piece in case['pieces']:
            anchor, fragment = piece['anchor'], piece['text']
            require(anchor and fragment and text.count(anchor) == 1 and anchor.count(fragment) == 1,
                    f'{ref}:{word}: missing or ambiguous literal anchor {anchor!r} / {fragment!r}')
            expected.update(meaning_chars(fragment, text.index(anchor) + anchor.index(fragment)))
        require(expected and expected == owners[word], f'{ref}:{word}: independently reviewed letters differ')
    require(changed_targets <= covered, f'Changed selections lack literal cases: {sorted(changed_targets - covered)}')
    require([c['ref'] for c in corrections] == changed['source'], 'Correction receipt coverage differs')
    require(prose_changes == verification['changedMainTextRefs'], 'Unexpected full-text change')
    require(summary_changes == verification['changedSummaryRefs'], 'Unexpected summary change')
    require(len(changed_targets) == verification['changedWordSelections'], 'Selection change count differs')

    manifest_bytes = (ROOT / RUNTIME / 'manifest.json').read_bytes()
    require(manifest_bytes == (ROOT / EXPORT / 'manifest.json').read_bytes(), 'Manifests differ')
    manifest = json.loads(manifest_bytes)
    require([entry['surah'] for entry in manifest['surahs']] == list(range(2, 115)),
            'Manifest surah coverage/order differs')
    for entry in manifest['surahs']:
        surah = entry['surah']
        require(entry['sha256'] == sha((ROOT / RUNTIME / f'{surah:03}.json').read_bytes()), 'Stale runtime hash')
        require(entry['sourceSha256'] == sha((ROOT / SOURCE / f'surah-{surah:03}.json').read_bytes()), 'Stale source hash')
    require(manifest['fatihaSha256'] == sha((ROOT / 'app/src/main/assets/fatiha-hindi.json').read_bytes()),
            'Stale Fatiha runtime hash')
    require(manifest['fatihaExportSha256'] == sha((ROOT / EXPORT / '001.json').read_bytes()),
            'Stale Fatiha export hash')
    for key, expected in {'juzRange': [6, 6], 'firstRef': '4:148', 'lastRef': '5:81',
                          'ayahCount': 110, 'wordCount': 2503, 'openingWordCount': 4,
                          'report': str(HERE.relative_to(ROOT)) + '/README.md'}.items():
        require(manifest['latestAudit'].get(key) == expected, f'Wrong latest audit {key}')
    require(manifest['ayahCount'] == 6236, 'Complete Quran count changed')
    require(manifest['version'] == '1.3.9'
            and manifest['priorFocusedJuzFourAudit']['juzRange'] == [4, 4]
            and manifest['priorFocusedJuzThreeAudit']['juzRange'] == [3, 3],
            'Integrated edition must retain earlier focused audit metadata')
    native = verification['native']
    require(verification['nativeFinalStatus'] == 'PASS' and native['inputsStableAcrossFinalRun']
            and native['preparedInputsAndExecutedTestMatchWorkingTree'], 'Native run was not stable and complete')
    run = native['finalNativeRun']
    require((run['tests'], run['failures'], run['errors'], run['skipped']) == (5, 0, 0, 0),
            'Final native test outcome differs')
    require({m['name'] for m in run['methods']} == {
        'productionTapsForEveryJuzSixWord', 'juzSixShortHindiWordTapAndHoldKeepExactTargets',
        'reviewedJuzSixLiteralTargetsKeepCompleteContext', 'juzSixReviewedBaseMeaningsAndNotesStayVisible',
        'juzFourHindiBoundaryTapsAndHoldKeepExactTargets'},
        'Final native methods differ')
    for path, expected in native['finalInputSha256'].items():
        require(sha((ROOT / path).read_bytes()) == expected, f'Native input changed after final run: {path}')
    for path, expected in run['preparedProductionInputSha256'].items():
        require(sha((ROOT / path).read_bytes()) == expected, f'Prepared production source differs: {path}')
    require(sha((HERE.parent / 'native-reader/ReaderHitTest.java').read_bytes())
            == run['executedTestSourceSha256'], 'Executed native test differs from the committed test')
    print(json.dumps({'result': 'PASS', 'baseCommit': BASE, 'initialReviewBaseCommit': REVIEW_BASE,
                      'ayahs': 110, 'bodyWords': 2503,
                      'openingWords': 4, 'changedAyahsByLayer': {k: len(v) for k, v in changed.items()},
                      'changedWordSelections': len(changed_targets), 'literalCases': len(cases),
                      'changedMainTextRefs': prose_changes, 'changedSummaryRefs': summary_changes,
                      'outOfScopeAyahsPreserved': 6126, 'protectedFilesByteIdentical': len(tracked - mutable),
                      'canonicalArabicPreserved': True, 'nativeInputsVerified': len(native['finalInputSha256'])},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, KeyError, ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f'Para 6 verification FAILED: {error}', file=sys.stderr)
        sys.exit(1)
