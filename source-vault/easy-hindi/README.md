# Aaris easy Hindi reading layer

Original Arabic-based Hindi for surahs 2–20, compared with the existing Jalandhari, Omari and Saheeh reference editions. The original source snapshots and Quran Arabic remain unchanged.

The accepted first release contains 1,466 authored ayahs in surahs 2–10 and seven Al-Fatihah ayahs. The extension adds 1,010 ayahs in surahs 11–20, making 2,483 ayahs through Ta-Ha 20:135. The original 1–10 editable and generated ayah files are preserved byte-for-byte. The app selects this edition on a fresh installation and respects an existing saved translation choice. The builder rejects missing ayahs or missing links and publishes the manifest only after all nineteen editable surahs pass validation. Dated review records describe the actual source, language and final review scope for the extension.

`surah-002.json` through `surah-020.json` contain the editable Hindi, canonical Arabic word ranges, authored alignments and teaching notes. The authoring tools use a `{3}` marker to link a Hindi fragment to canonical Arabic word 3; `{3-4}` is an explicit phrase group and `{0}` is punctuation, bridging grammar, or explicitly documented contextual wording such as a supplied speaker or an implied clause completion. Repeated markers represent split Hindi spans. Markers never appear in reader text. Generated Android assets, expanded exports and final source/runtime hashes are described in `docs/easy-hindi.md`; review records are in `docs/easy-hindi-reviews/`.

AI source comparison is not a claim of a scholarly certification. Modern reference translations retain their original rights and attribution.
