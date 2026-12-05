#!/usr/bin/env python3
"""Prepare the reviewed native reader harness outside the checkout.

Copies current production Java; downloads only two pinned AndroidX AARs when
local archives are not supplied. Maven resolves the remaining pinned POM deps.
No generated classes, native libraries, archives or dependency jars are committed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request
import zipfile

APP_SOURCES = (
    'Appearance.java', 'ArabicText.java', 'ContentStore.java', 'EasyHindiStore.java',
    'Glass.java', 'LinkedAyahTranslation.java', 'QuranText.java',
    'ReadingAlignment.java', 'RoundedTextHighlight.java', 'TranslationStore.java',
)
ARCHIVES = {
    'monitor': (
        'https://dl.google.com/dl/android/maven2/androidx/test/monitor/1.8.0/monitor-1.8.0.aar',
        '56cb7496a06d9f2dca7d3ff76c50a8a30bd18e00a24a3b267d5a31437b278e67',
    ),
    'idling': (
        'https://dl.google.com/dl/android/maven2/androidx/test/espresso/espresso-idling-resource/3.7.0/espresso-idling-resource-3.7.0.aar',
        '5ff62326b49c308c1d060466ae3cf4aa0e3deaf9295f077a6886048dda3e9b14',
    ),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--workdir', type=Path, required=True)
    parser.add_argument('--monitor-aar', type=Path)
    parser.add_argument('--idling-aar', type=Path)
    args = parser.parse_args()
    repo, work = args.repo.resolve(), args.workdir.resolve()
    here = Path(__file__).resolve().parent
    if work.exists() and any(work.iterdir()):
        parser.error('--workdir must be absent or empty')
    package = work / 'src/test/java/com/aaris/quran'
    package.mkdir(parents=True)
    (work / 'libs').mkdir()
    shutil.copy2(here / 'pom.xml', work / 'pom.xml')
    shutil.copy2(here / 'ReaderHitTest.java', package / 'ReaderHitTest.java')
    inputs = {}
    for name in APP_SOURCES:
        source = repo / 'app/src/main/java/com/aaris/quran' / name
        shutil.copy2(source, package / name)
        inputs[str(source.relative_to(repo))] = sha256(source)
    core = repo / 'core/src/main/java/com/aaris/quran/core'
    shutil.copytree(core, package / 'core')
    for source in sorted(core.rglob('*.java')):
        inputs[str(source.relative_to(repo))] = sha256(source)
    for name, (url, expected) in ARCHIVES.items():
        archive = work / 'libs' / (name + '.aar')
        local = getattr(args, name + '_aar')
        if local:
            shutil.copy2(local, archive)
        else:
            urllib.request.urlretrieve(url, archive)
        if sha256(archive) != expected:
            raise ValueError('Unexpected SHA-256 for ' + name + ' AAR')
        with zipfile.ZipFile(archive) as contents:
            (work / 'libs' / (name + '.jar')).write_bytes(contents.read('classes.jar'))
    (work / 'prepared-inputs.sha256.json').write_text(json.dumps(inputs, indent=2) + '\n')
    print('Prepared harness:', work)
    print('Run Maven with -Daaris.repo=' + str(repo) + ' -Dtest=ReaderHitTest test')


if __name__ == '__main__':
    main()
