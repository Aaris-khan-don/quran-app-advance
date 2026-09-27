# HadeethEnc Arabic Hadith source

This lane keeps the official **Arabic** HadeethEnc source as a separate evidence collection.
English, Urdu, Hindi, and other Hadith translations are intentionally not stored in the app.

## Source and use policy

- Provider: https://hadeethenc.com
- Official developer/content policy:
  https://github.com/IslamHouse-API/multilingual-quran-hadith-islamic-content-database-api-hub
- Source wording and provenance remain unchanged.
- The active Arabic workbook is checksum-locked and builds are network-free.

## Acquisition boundary

`tools/acquire_hadeethenc.py` is maintainer-only. It downloads only the Arabic XLSX from the
official HTTPS host, validates the source/version/container, and updates the pinned manifest.
Normal Android builds never download Hadith content.

## Arabic-only invariant

The generated Hadith SQLite contains the original Arabic narration, references, and attributed
grade assertions where supplied. It contains no HadeethEnc translation rows, translated
explanations, or translated search context.
