# Hadith source vault

This directory is the only accepted input location for Aaris offline Hadith source packs.

## Active pack

A build becomes Hadith-enabled only when this file exists:

`source-vault/hadith/active/manifest.json`

The active pack must contain local source files, permission/license evidence and exact SHA-256
hashes. `tools/build_hadith.py` performs no network access and refuses an empty pack, missing
license evidence, changed source bytes, duplicate IDs or broken references.

The Android build then creates two generated assets:

- `app/src/main/assets/hadith.sqlite`
- `app/src/main/assets/hadith-manifest.json`

Those generated assets are checksum-verified again on the phone before the database is opened
read-only.

## Content target

`tools/hadith-catalog.json` records the current full top-level Sunnah.com collection catalog as a
coverage target. A catalog entry is not considered installed until actual source records for that
edition are present in the verified pack.

## Editing policy

Never overwrite imported Arabic/source text to make a correction. Add a new source edition/version,
or put Aaris-authored translation/explanation in a separate editable layer. Grades remain attributed
assertions with grader and source version.

## JSONL record types

A source pack may split records across many `.jsonl` files. Supported records are
`collection`, `book`, `chapter` and `hadith`. See `manifest.example.json` and
`records.example.jsonl` for the minimum shape.

Large licensed source archives should be kept with a pinned checksum using Git LFS or an immutable
release asset rather than silently downloaded during the app build.


## Official Sunnah.com API acquisition

Aaris includes `tools/acquire_sunnah_api.py` for a **one-time source-vault import** through
Sunnah.com's documented API. It is deliberately not a website scraper.

The importer requires:

1. an API key in the `SUNNAH_API_KEY` environment variable;
2. a local file containing the applicable redistribution/offline permission or license evidence;
3. a factual `--redistribution-basis` description.

Example:

```sh
export SUNNAH_API_KEY='...'
python3 tools/acquire_sunnah_api.py \
  --permission-file /private/path/SUNNAH_PERMISSION.txt \
  --redistribution-basis 'Written permission for an offline Aaris snapshot'
```

The key is never written to the repository. Raw API responses are retained under
`active/raw/`, normalized source records are split by collection under `active/records/`,
all bytes are SHA-256 locked, and only then is `active/manifest.json` finalized.

By default the acquisition refuses to finalize unless the API exposes every title in
`tools/hadith-catalog.json`. `--allow-partial-catalog` exists only for development and a partial
pack must never be described as the full Aaris Hadith library.

The next Android build deterministically generates `hadith.sqlite` from the source vault. Runtime
reading/search remains completely offline.


## Vendored Arabic core-nine fallback

Aaris now also carries a pinned Arabic-only fallback source under
`source-vault/hadith/open-hadith-data/`, based on Open-Hadith-Data at upstream commit
`1515f6cba21efed20d8916bf55acef1dffa0d2d5`.

The nine collections are Bukhari, Muslim, Nasa'i, Abu Dawud, Tirmidhi, Ibn Majah, Muwatta Malik,
Musnad Ahmad and Darimi. Large upstream CSVs may be stored as byte-preserving `.parts/` chunks.
`tools/prepare_open_hadith_data.py` reconstructs the original byte stream and verifies the
upstream Git blob SHA-1 before parsing it.

This fallback intentionally imports **Arabic source text only**. It does not infer book/chapter
boundaries, translations, grades or commentary that the pinned source does not contain. A future
full-catalog active pack can replace this fallback without changing the Android runtime reader.

## Offline English supplements

The Arabic core is immutable; separately verified translation layers are attached below its
records. The fallback order is HadeethEnc, the official Sunnah sample, IslamHouse Muslim, CTAN
English, the pinned gurgutan bilingual snapshot, then explicitly attributed CTAN parallel
narrations. A lower-priority source never replaces an existing English translation.

- `gurgutan-sunnah-ar-en/ahmad-darimi-en/` freezes 1,337 Ahmad Arabic/English pairs with unique
  complete normalized Arabic identity. The source's 3,406 Darimi rows all have empty English;
  `source-diagnostics.json` records that limitation rather than treating Arabic rows as bilingual.
- `ctan-hadith/en-parallel-exact/` contains 169 Ahmad and 12 Darimi candidates with the same final
  narrator and complete narration wording in another named source collection. The original
  collection/record and differing outer chain remain visible, and source grades are not copied.
  These are labelled parallel-narration English, not direct translations of the target edition.

- `aaris-editorial/ibnmajah-en-completion/` fills the final 36 English gaps in the pinned local
  Ibn Majah edition with Aaris project-authored editorial renderings. These rows are explicitly
  labelled as editorial rather than an external edition translation, transfer no grade, and are
  fallback-only so a future verified source translation can supersede them without changing Arabic.

The source-backed snapshots include original Arabic evidence, unchanged published English, pinned upstream
hashes, core hashes and license evidence. The editorial snapshot instead pins every English body to
its immutable local record number and records its project authorship. Acquisition scripts are maintainer-only; normal
`prepare_open_hadith_data.py`, `build_hadith.py`, Android builds and app reading/search consume
checked-in files without downloading Hadith data. See `docs/hadith-translation-audit-20260927.md`
for actual installed counts after overlap removal and the remaining translation gaps.
