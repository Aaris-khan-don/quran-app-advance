# Hadith source vault

This directory contains the immutable, offline Hadith evidence bundled by Aaris.

## Arabic-only policy

The Hadith pack contains **Arabic source text only**. It preserves collection/record identity,
references, vocalization provenance, and attributed grades where the pinned source provides them.
It does **not** bundle English, Urdu, Hindi, Bangla, or other Hadith translations; translated
explanations; translation search indexes; or translation fallback overlays.

Quran translations under `source-vault/translations/` are a separate Quran feature and are not
affected by this Hadith policy.

## Frozen local sources

Normal builds and runtime are network-free. Hadith content is built only from checked-in,
checksum-locked source snapshots:

- `source-vault/hadith/open-hadith-data/` — pinned vocalized Arabic for Bukhari, Muslim, Nasa'i,
  Abu Dawud, Tirmidhi, Ibn Majah, Muwatta Malik, Musnad Ahmad, and Darimi.
- `source-vault/hadith/hadeethenc/current/ar.xlsx` — pinned Arabic-only HadeethEnc evidence.

Network acquisition/import scripts and GitHub capture workflows are intentionally absent. URLs in
source manifests are provenance metadata only; they are never contacted by the app or build.

## Build contract

`tools/prepare_open_hadith_data.py` verifies the pinned local bytes and creates a generated
Arabic-only source pack. `tools/build_hadith.py` then builds the immutable SQLite evidence asset.
The Android app opens that asset read-only after checksum and SQLite integrity verification.

The verifier rejects translation-era tables/columns, translated payload files, non-Arabic language
coverage, runtime network dependencies, or reintroduced Hadith acquisition wiring.

Never overwrite imported Arabic to make a correction. Add a new reviewed source edition/version
with explicit provenance instead.
