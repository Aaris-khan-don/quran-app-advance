# Aaris easy Hindi reading layer

Original Arabic-based Hindi for surahs 2–10, compared with the existing Jalandhari, Omari and Saheeh reference editions. The original source snapshots and Quran Arabic remain unchanged.

Authoring, word/phrase alignment, source comparison, independent AI review and structural checks are complete for all 1,466 ayahs in surahs 2–10. Together with the accepted seven Al-Fatihah ayahs, the offline pack contains 1,473 ayahs through Yunus 10:109. The app selects this edition on a fresh installation and respects an existing saved translation choice. The builder rejects missing ayahs or missing links and publishes the manifest only after all nine new surahs pass validation.

`surah-002.json` through `surah-010.json` contain the editable Hindi, canonical Arabic word ranges, authored alignments and teaching notes. The authoring tools use a `{3}` marker to link a Hindi fragment to canonical Arabic word 3; `{3-4}` is an explicit phrase group and `{0}` is punctuation or bridging grammar. Repeated markers represent split Hindi spans. Markers never appear in reader text. Generated Android assets, expanded exports and final source/runtime hashes are described in `docs/easy-hindi.md`; review records are in `docs/easy-hindi-reviews/`.

AI source comparison is not a claim of a scholarly certification. Modern reference translations retain their original rights and attribution.
