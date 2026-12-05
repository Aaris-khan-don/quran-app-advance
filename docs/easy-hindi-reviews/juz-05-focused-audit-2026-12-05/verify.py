#!/usr/bin/env python3
"""Verify Para 5 while preserving the subsequently merged Para 4 main baseline.

Read-only: compares source, shipped assets and expanded exports without fetching,
rebuilding or writing files. Literal cases are independently authored review
expectations; hashes and runtime agreement alone do not prove semantic accuracy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

ORIGINAL_BASE = '95b67fef0f83d72e354d18587353e4b4fa6b6454'
BASE = 'be03e5016c0f2157ac2596124aa7330d54e8510e'
APPROVED_PARA_FIVE = '23b0aa16b9a9991658a3d40597e0f26ce4912368'
AUDIT = 'docs/easy-hindi-reviews/juz-05-focused-audit-2026-12-05'
SOURCE = 'source-vault/easy-hindi'
RUNTIME = 'app/src/main/assets/easy-hindi'
EXPORT = 'data/easy-hindi'
SCOPE = tuple(f'4:{a}' for a in range(24, 148))
SCOPE_SET = set(SCOPE)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], stderr=subprocess.PIPE)


def base_bytes(repo, path):
    return git(repo, 'show', f'{BASE}:{path}')


def row_index(data, surah, runtime=False):
    if runtime:
        require(data.get('surah') == surah, f'Runtime surah header mismatch: {surah}')
        return {f'{surah}:{number}': row for number, row in data['verses'].items()}
    require(isinstance(data, list), f'Expected ordered source/export array: {surah}')
    refs = [row['ref'] for row in data]
    require(len(set(refs)) == len(refs), f'Duplicate array coordinates: {surah}')
    return dict(zip(refs, data))


def meaning_chars(text, offset=0):
    return {offset + i for i, char in enumerate(text) if unicodedata.category(char)[0] in 'LMN'}


def selections(row, expanded=False):
    """Select positions in the unchanged Hindi sentence, ignoring span splitting."""
    text, owners, ordered_words = '', {}, []
    for index, clause in enumerate(row['clauses']):
        if index:
            text += ' '
        if expanded:
            groups = {}
            for token in clause['arTokens']:
                word = int(token['id'][1:])
                ordered_words.append(word)
                groups.setdefault(token.get('groupId', token['id']), []).append(word)
            segments = []
            for token in clause['hiTokens']:
                ids = ([] if token['linkId'] is None else [token['linkId']]) + token.get('sharedLinkIds', [])
                targets = [word for group in ids for word in groups[group]]
                segments.append((token['text'], targets))
        else:
            groups = {link[0]: list(range(link[0], link[1] + 1)) for link in clause['links']}
            for link in clause['links']:
                ordered_words.extend(groups[link[0]])
            segments = []
            for segment in clause['hindi']:
                ids = ([] if segment[0] == 0 else [segment[0]]) + (segment[2] if len(segment) == 3 else [])
                targets = [word for first in ids for word in groups[first]]
                segments.append((segment[1], targets))
        for fragment, targets in segments:
            chars = meaning_chars(fragment, len(text))
            for word in targets:
                owners.setdefault(word, set()).update(chars)
            text += fragment
    require(ordered_words == list(range(1, len(ordered_words) + 1)), 'Arabic link/token coverage is not ordered and complete')
    for word in ordered_words:
        owners.setdefault(word, set())
    require(text == row['fullAyahEasy'], 'Joined Hindi spans differ from the preserved full sentence')
    return text, owners


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, help='Checkout root; normally inferred from this committed script')
    parser.add_argument('--literal-cases', type=Path, help='Override the adjacent literal-cases.json for preparation only')
    parser.add_argument('--content-only', action='store_true',
                        help='Preparation only: verify merged content before native integration evidence is recorded; reports PASS_CONTENT_ONLY')
    args = parser.parse_args()
    here = Path(__file__).resolve()
    repo = args.repo.resolve() if args.repo else here.parents[3]
    require((repo / '.git').exists(), f'Not a Git checkout: {repo}; pass --repo')
    for label, commit in (('preservation baseline', BASE), ('original review baseline', ORIGINAL_BASE),
                          ('approved Para 5 content', APPROVED_PARA_FIVE)):
        require(git(repo, 'rev-parse', f'{commit}^{{commit}}').decode().strip() == commit,
                f'Pinned {label} commit is unavailable locally')

    # Every non-target source/runtime/export file must retain exactly its base bytes.
    protected_roots = (SOURCE, RUNTIME, EXPORT)
    tracked = set(git(repo, 'ls-tree', '-rz', '--name-only', BASE, '--', *protected_roots).decode().rstrip('\0').split('\0'))
    present = {str(path.relative_to(repo)) for directory in protected_roots
               for path in (repo / directory).rglob('*') if path.is_file()}
    require(tracked == present, f'Protected file inventory changed: {sorted(tracked ^ present)}')
    mutable = {f'{SOURCE}/surah-{s:03d}.json' for s in (4,)}
    mutable |= {f'{directory}/{s:03d}.json' for directory in (RUNTIME, EXPORT) for s in (4,)}
    manifests = {f'{directory}/manifest.json' for directory in (RUNTIME, EXPORT)}
    unchanged_files = 0
    for path in sorted(tracked - mutable - manifests):
        require((repo / path).read_bytes() == base_bytes(repo, path), f'Out-of-scope file changed: {path}')
        unchanged_files += 1
    for path in ('source-vault/tanzil/quran-uthmani.txt', 'source-vault/tanzil/quran-data.js',
                 'app/src/main/assets/fatiha-hindi.json'):
        require((repo / path).read_bytes() == base_bytes(repo, path), f'Canonical Arabic/opening data changed: {path}')

    for path in git(repo, 'ls-tree', '-r', '--name-only', BASE, '--', 'source-vault/translations').decode().splitlines():
        require((repo / path).read_bytes() == base_bytes(repo, path), f'Archived reference translation changed: {path}')

    canonical, openings = {}, {}
    for line in (repo / 'source-vault/tanzil/quran-uthmani.txt').read_text().splitlines():
        if not re.match(r'^\d+\|\d+\|', line):
            continue
        surah, ayah, text = line.split('|', 2)
        words = [word for word in text.split() if re.search('[\u0621-\u064a\u0671]', word)]
        ref = f'{surah}:{ayah}'
        prefix = 4 if ayah == '1' and surah not in ('1', '9') else 0
        canonical[ref], openings[ref] = words[prefix:], words[:prefix]
    require(len(canonical) == 6236, 'Canonical ayah coverage differs from 6,236')
    require(len(SCOPE) == 124 and sum(len(canonical[ref]) for ref in SCOPE) == 2579, 'Para 5 canonical coverage/count mismatch')
    require(sum(len(openings[ref]) for ref in SCOPE) == 0, 'Para 5 opening-word count differs from zero')

    current, previous, changed = {}, {}, {}
    for layer, directory in (('source', SOURCE), ('runtime', RUNTIME), ('expanded', EXPORT)):
        current[layer], previous[layer], changed[layer] = {}, {}, []
        for surah in (4,):
            filename = f'surah-{surah:03d}.json' if layer == 'source' else f'{surah:03d}.json'
            path = f'{directory}/{filename}'
            before = row_index(json.loads(base_bytes(repo, path)), surah, layer == 'runtime')
            approved = row_index(json.loads(git(repo, 'show', f'{APPROVED_PARA_FIVE}:{path}')),
                                 surah, layer == 'runtime')
            after = row_index(json.loads((repo / path).read_bytes()), surah, layer == 'runtime')
            expected_refs = [ref for ref in canonical if ref.startswith(f'{surah}:')]
            require(list(before) == list(after) == expected_refs, f'{layer} {surah}: coordinate array/order changed')
            for ref, row in after.items():
                for key in ('fullAyahEasy', 'teacherSummary'):
                    require(row[key] == before[ref][key], f'{layer} {ref}: original {key} changed')
                if ref not in SCOPE_SET:
                    require(row == before[ref], f'{layer} {ref}: out-of-scope ayah changed')
                else:
                    require(row == approved[ref], f'{layer} {ref}: approved Para 5 content changed during integration')
                if row != before[ref]:
                    changed[layer].append(ref)
                if layer == 'expanded':
                    original_arabic = [(token['id'], token['text']) for clause in before[ref]['clauses'] for token in clause['arTokens']]
                    final_arabic = [(token['id'], token['text']) for clause in row['clauses'] for token in clause['arTokens']]
                    require(final_arabic == original_arabic == [(f'w{i}', word) for i, word in enumerate(canonical[ref], 1)],
                            f'{ref}: original Arabic word text or position changed')
            current[layer].update(after)
            previous[layer].update(before)
        require(SCOPE_SET <= set(current[layer]), f'{layer}: missing Para 5 ayahs')

    material = set()
    added_chars = removed_chars = 0
    selected = {}
    for ref in SCOPE:
        body_count = len(canonical[ref])
        require(current['runtime'][ref]['wordCount'] == body_count, f'{ref}: runtime word count differs from Arabic')
        final_sets = []
        for layer in ('source', 'runtime', 'expanded'):
            sentence, word_sets = selections(current[layer][ref], layer == 'expanded')
            require(len(word_sets) == body_count, f'{layer} {ref}: incomplete word target coverage')
            final_sets.append((sentence, word_sets))
        require(final_sets[0] == final_sets[1] == final_sets[2], f'{ref}: source/runtime/export selections disagree')
        old_text, old_sets = selections(previous['runtime'][ref])
        sentence, word_sets = final_sets[1]
        require(old_text == sentence, f'{ref}: sentence changed during comparison')
        selected[ref] = (sentence, word_sets)
        for word in range(1, body_count + 1):
            if old_sets[word] != word_sets[word]:
                material.add((ref, word))
                added_chars += len(word_sets[word] - old_sets[word])
                removed_chars += len(old_sets[word] - word_sets[word])

    case_path = args.literal_cases or repo / AUDIT / 'literal-cases.json'
    cases = json.loads(case_path.read_text())
    require(isinstance(cases, list) and len(cases) == 113, 'Expected all 113 independently authored literal examples')
    covered = set()
    for case in cases:
        ref, word = f"{case['surah']}:{case['ayah']}", case['word']
        require(ref in SCOPE_SET, f'Literal example outside Para 5: {ref}')
        require((ref, word) not in covered, f'Duplicate literal example: {ref}:{word}')
        covered.add((ref, word))
        sentence, word_sets = selected[ref]
        require(word in word_sets, f'Literal example word does not exist: {ref}:{word}')
        expected = set()
        require(case['pieces'], f'Empty literal expectation: {ref}:{word}')
        for piece in case['pieces']:
            anchor, fragment = piece['anchor'], piece['text']
            require(anchor and fragment and sentence.count(anchor) == 1, f'{ref}:{word}: missing/ambiguous anchor {anchor!r}')
            require(fragment in anchor, f'{ref}:{word}: fragment is absent from its anchor')
            first = sentence.index(anchor) + anchor.index(fragment)
            expected.update(meaning_chars(fragment, first))
        require(expected == word_sets[word], f'{ref}:{word}: literal meaning-character expectation differs from selected text')
    missing = material - covered
    require(not missing, f'Changed meaningful targets lack literal examples: {sorted(missing)}')

    # Every changed visible word meaning has a separate human-readable oracle.
    # The native harness checks their actual popup/note rendering; this checks
    # that no changed record escapes that independently authored case set.
    meaning_cases = json.loads((repo / AUDIT / 'meaning-cases.json').read_text())
    require(len(meaning_cases) == 71, 'Expected all 71 independent meaning/note examples')
    meaning_covered = {(f"{case['surah']}:{case['ayah']}", case['word']) for case in meaning_cases}
    require(len(meaning_covered) == len(meaning_cases), 'Duplicate meaning/note example')
    require(all(ref in SCOPE_SET for ref, word in meaning_covered), 'Meaning example outside Para 5')
    meaning_fields = ('baseMeaning', 'baseMeaningScope', 'baseMeaningSource', 'contextMeaning',
                      'meaningScope', 'groupMeaning', 'teacherNote')
    changed_meanings = set()
    for ref in SCOPE:
        old_words = {int(token['id'][1:]): token for clause in previous['expanded'][ref]['clauses']
                     for token in clause['arTokens']}
        new_words = {int(token['id'][1:]): token for clause in current['expanded'][ref]['clauses']
                     for token in clause['arTokens']}
        for word, token in new_words.items():
            if any(token.get(key) != old_words[word].get(key) for key in meaning_fields):
                changed_meanings.add((ref, word))
    require(changed_meanings <= meaning_covered,
            f'Changed meanings lack independent popup cases: {sorted(changed_meanings - meaning_covered)}')

    manifest_bytes = (repo / RUNTIME / 'manifest.json').read_bytes()
    require(manifest_bytes == (repo / EXPORT / 'manifest.json').read_bytes(), 'Runtime/export manifests differ')
    manifest = json.loads(manifest_bytes)
    require([item['surah'] for item in manifest['surahs']] == list(range(2, 115)), 'Manifest surah coverage/order differs')
    for item in manifest['surahs']:
        surah = item['surah']
        require(item['sha256'] == sha256((repo / RUNTIME / f'{surah:03d}.json').read_bytes()), f'{surah}: stale runtime SHA-256')
        require(item['sourceSha256'] == sha256((repo / SOURCE / f'surah-{surah:03d}.json').read_bytes()), f'{surah}: stale source SHA-256')
    require(manifest['fatihaSha256'] == sha256((repo / 'app/src/main/assets/fatiha-hindi.json').read_bytes()), 'Stale Fatiha runtime hash')
    require(manifest['fatihaExportSha256'] == sha256((repo / EXPORT / '001.json').read_bytes()), 'Stale Fatiha export hash')
    audit = manifest['latestAudit']
    for key, value in {'juzRange': [5, 5], 'firstRef': '4:24', 'lastRef': '4:147', 'ayahCount': 124,
                       'wordCount': 2579, 'openingWordCount': 0, 'report': AUDIT + '/README.md'}.items():
        require(audit.get(key) == value, f'Manifest audit {key} differs from the focused scope')
    require(manifest['ayahCount'] == 6236, 'Manifest total ayah count changed')
    main_manifest = json.loads(base_bytes(repo, f'{RUNTIME}/manifest.json'))
    require(manifest['version'] == '1.3.9', 'Integrated edition must be 1.3.9')
    require(manifest.get('priorFocusedJuzFourAudit') == main_manifest['latestAudit'],
            'The merged Para 4 audit metadata was not retained exactly')
    for key, value in main_manifest.items():
        if key not in ('version', 'latestAudit', 'reviewStatus', 'surahs'):
            require(manifest.get(key) == value, f'Existing main manifest history/identity changed: {key}')
    require(set(main_manifest['reviewStatus'].split('; ')) <= set(manifest['reviewStatus'].split('; ')),
            'A prior main review-status record was removed')

    recorded_inputs_checked = 0
    if not args.content_only:
        evidence = json.loads((repo / AUDIT / 'verification.json').read_text())
        integration = evidence['integration']
        historical = json.loads(git(repo, 'show', f'{APPROVED_PARA_FIVE}:{AUDIT}/verification.json'))
        for key, value in historical.items():
            require(evidence.get(key) == value, f'Historical pre-integration verification evidence was rewritten: {key}')
        require(evidence['baselineCommit'] == ORIGINAL_BASE, 'Historical review baseline was rewritten')
        require(integration['preservationBaselineCommit'] == BASE, 'Integration preservation baseline differs')
        require(integration['approvedParaFiveCommit'] == APPROVED_PARA_FIVE, 'Integration approved-content commit differs')
        recorded_inputs = integration['currentInputSha256']
        require(isinstance(recorded_inputs, dict) and recorded_inputs, 'Current integration input hashes are missing')
        for path, expected in recorded_inputs.items():
            require((repo / path).is_file(), f'Recorded current integration input is missing: {path}')
            require(sha256((repo / path).read_bytes()) == expected, f'Current integration input hash differs: {path}')
            recorded_inputs_checked += 1
        native = integration['nativeVerification']
        require(native['inputsUnchangedAcrossRun'] is True, 'Integrated native inputs changed during the run')
        require(native['finalRun']['counts'] == {'tests': 10, 'failures': 0, 'errors': 0, 'skipped': 0},
                'The recorded integrated Para 4/5 and legacy-boundary native suite did not pass all 10 methods')
        for field in ('runtimeInputsBeforeRun', 'preparedProductionInputs'):
            for path, expected in native[field].items():
                require(recorded_inputs.get(path) == expected, f'Current hashes omit/disagree with native {field}: {path}')
        require(recorded_inputs['docs/easy-hindi-reviews/native-reader/ReaderHitTest.java']
                == native['compiledTestSourceSha256'], 'Recorded native test source differs from the compiled copy')

    summary = {
        'result': 'PASS_CONTENT_ONLY' if args.content_only else 'PASS', 'baseCommit': BASE,
        'originalReviewBaselineCommit': ORIGINAL_BASE, 'approvedParaFiveCommit': APPROVED_PARA_FIVE,
        'ayahs': 124, 'bodyWords': 2579, 'openingWords': 0,
        'changedAyahsByLayer': {key: len(refs) for key, refs in changed.items()},
        'changedAyahRefs': changed['source'], 'meaningfulChangedWordSelections': len(material),
        'addedMeaningCharacterMemberships': added_chars, 'removedMeaningCharacterMemberships': removed_chars,
        'literalCases': len(cases), 'changedSelectionsCovered': len(material & covered),
        'changedMeaningOrNoteRecords': len(changed_meanings), 'meaningCases': len(meaning_cases),
        'changedMeaningRecordsCovered': len(changed_meanings & meaning_covered),
        'retainedMeaningOrNoteControls': len(meaning_covered - changed_meanings),
        'unchangedControlsOrMeaningOnlyCases': len(covered - material),
        'outOfScopeAyahsPreserved': 6236 - len(SCOPE), 'otherProtectedFilesByteIdentical': unchanged_files,
        'originalHindiSentencesAndSummariesPreserved': True, 'canonicalArabicPreserved': True,
        'manifestRuntimeAndSourceHashesChecked': len(manifest['surahs']),
        'approvedParaFiveRowsPreservedPerLayer': len(SCOPE),
        'mergedParaFourAuditHistoryPreserved': True,
        'recordedIntegrationInputsChecked': recorded_inputs_checked,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, KeyError, ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f'Para 5 verification FAILED: {error}', file=sys.stderr)
        sys.exit(1)
