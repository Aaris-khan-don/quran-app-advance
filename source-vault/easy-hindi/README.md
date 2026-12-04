# Aaris easy Hindi reading layer

Original Arabic-based Hindi for the complete Quran, with Jalandhari as the principal comparison reference and the existing Omari and Saheeh editions available for additional checks. The original source snapshots and Quran Arabic remain unchanged.

The accepted first release contains 1,466 authored ayahs in surahs 2–10 and seven Al-Fatihah ayahs. The next extensions added 1,010 ayahs in surahs 11–20 and 986 in surahs 21–30. Version 1.3.0 completes all remaining 2,767 ayahs in surahs 31–114, bringing the edition to 6,236 ayahs through An-Nas 114:6. The accepted 1–30 editable and generated ayah files are preserved byte for byte.

The app selects this edition on a fresh installation and respects an existing saved translation choice. The builder rejects missing ayahs or links and publishes the manifest only after all 113 editable surahs pass validation, together with the existing Al-Fatihah asset. Dated review records distinguish actual source-based authoring, independent source comparison, language review, own-author returned reading and independent error review. A final hash match verifies the reviewed bytes; it does not itself constitute a semantic read.

`surah-002.json` through `surah-114.json` contain the editable Hindi, canonical Arabic word ranges, authored alignments and teaching notes. The authoring tools use a `{3}` marker to link a Hindi fragment to canonical Arabic word 3; `{3-4}` is an explicit phrase group and `{0}` is punctuation, bridging grammar, or explicitly documented contextual wording such as a supplied speaker or an implied clause completion. Repeated markers represent split Hindi spans. Markers never appear in reader text. Generated Android assets, expanded exports and final source/runtime hashes are described in `docs/easy-hindi.md`; review records are in `docs/easy-hindi-reviews/`.

AI source comparison is not a claim of scholarly certification. Modern reference translations retain their original rights and attribution. This independently authored Hindi is attributed to Aaris, not presented as Jalandhari's translation.
