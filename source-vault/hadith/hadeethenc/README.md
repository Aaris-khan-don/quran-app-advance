# HadeethEnc Arabic source

This directory keeps a **frozen Arabic-only** HadeethEnc snapshot as a separate offline evidence
collection.

Kept locally:
- `current/ar.xlsx` — checksum-locked Arabic source workbook.
- `current/manifest.json` — version, hashes, record count, and provenance metadata.
- `TERMS.md` — retained source/terms evidence.

Not kept:
- English, Urdu, Hindi, or other translated HadeethEnc workbooks.
- Translated explanations or translation search context.
- Network acquisition scripts, CDN/download connectors, or automatic capture workflows.

The build reads only the checked-in snapshot. Source URLs in the manifest are provenance metadata;
they are not runtime or build dependencies. `tools/hadeethenc_source.py` converts the local Arabic
workbook into immutable Hadith records and keeps attributed grade assertions where supplied.
