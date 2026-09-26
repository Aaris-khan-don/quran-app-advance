# Hadith source vault

This directory is the only accepted input location for Aaris offline Hadith evidence.

## Default offline pack

Normal builds require no Hadith network/API access. When no explicit
`source-vault/hadith/active/manifest.json` is installed, Aaris deterministically builds from:

- `source-vault/hadith/open-hadith-data/` — pinned vocalized Arabic core-nine;
- `source-vault/hadith/hadeethenc/current/` — official Arabic + English + Urdu + Hindi
  HadeethEnc snapshots.

`tools/prepare_open_hadith_data.py` reconstructs and verifies the pinned Arabic source bytes,
then appends HadeethEnc as a **distinct evidence collection**. HadeethEnc language workbooks are
joined only by HadeethEnc's own numeric ID and Arabic identity; mismatches are withheld. Aaris does
not guess translations onto Bukhari/Muslim records by similar wording.

The Android build generates:

- `app/src/main/assets/hadith.sqlite`
- `app/src/main/assets/hadith-manifest.json`

Those generated assets are checksum-verified again on the phone before the database is opened
read-only.

## Translation-rights admission

Full translation text is accepted only when the source pack records source-specific redistribution
rights. `source-vault/hadith/TRANSLATION_RIGHTS.json` is the repository-level admission policy and
`tools/check_hadith_translation_rights.py` is fail-closed CI enforcement.

A translated source manifest must declare:

- `translation_rights.status = "ADMITTED"`;
- the non-Arabic languages covered;
- source-specific rights/permission evidence files;
- those same evidence files in `license_files`, hash-locked with the rest of the pack.

A public download, a GitHub repository licence, popularity, or attribution alone is **not** enough
to establish permission to redistribute a modern translator's full text.

The currently admitted multilingual source is HadeethEnc. Its official terms evidence and pinned
versions live under `source-vault/hadith/hadeethenc/`.

## Optional explicit active pack

A separately obtained pack may override the default only when this file exists:

`source-vault/hadith/active/manifest.json`

It must contain local source files, source-specific permission/license evidence and exact SHA-256
hashes. `tools/build_hadith.py` performs no network access and refuses missing rights evidence,
changed source bytes, duplicate IDs or broken references.

## Sunnah.com

Sunnah.com is not required by the app, release build, or runtime. A maintainer-only
`tools/acquire_sunnah_api.py` remains available for a future situation where an operator already
has official API access **and explicit offline/redistribution permission**. It is not a website
scraper and cannot finalize a translated pack without that permission file.

The API key is never written to Git or embedded in Android. No normal build invokes the acquisition
tool.

## Content target

`tools/hadith-catalog.json` records the major collection catalogue as a coverage target. A
catalogue entry is not considered installed until actual source records are present in a verified
local pack.

## Editing policy

Never overwrite imported Arabic/source text to make a correction. Add a new source edition/version,
or put separately licensed Aaris-authored material in a separate layer. Grades remain attributed
assertions with grader and source version. Translation presence never changes authenticity grading.

## JSONL record types

A source pack may split records across many `.jsonl` files. Supported records are
`collection`, `book`, `chapter` and `hadith`. See `manifest.example.json` and
`records.example.jsonl` for the minimum shape.

Large licensed source archives should be pinned with checksums using repository storage or an
immutable release asset; they must never be silently downloaded during the app build.
