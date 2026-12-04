# Easy Hindi for surahs 1–30

The Aaris Hindi edition contains the accepted seven Al-Fatihah ayahs and 3,462
authored ayahs from Al-Baqarah through Ar-Rum. Version 1.2.0 preserves all 2,483
ayahs through Ta-Ha and adds 986 ayahs in surahs 21–30. It is included in the APK and
is the initial translation choice on a fresh installation. A saved translation
choice on an existing installation is respected. For surahs 31–114 the app uses
the installed Al-Omari edition and keeps its actual attribution.

## Reader behavior

The normal reader shows a continuous Hindi paragraph. Tapping an Arabic word or
its linked Hindi span exposes the short meaning and highlights the corresponding
source word or phrase. The selected paragraph then opens into its authored
reading clauses, with connectors emphasized. Long-press keeps a short teaching
note visible. A phrase is highlighted as a phrase when the two languages do not
have an honest one-word correspondence.

Hindi order is independent of Arabic order. Repeated Hindi spans can point to
one Arabic source group. Supplied connective grammar, punctuation and explicitly
documented contextual wording have no invented Arabic counterpart. Contextual
wording can make a speaker or an implied clause completion clear; it is recorded
as supplied context rather than a separate Arabic word. These reading divisions are learning aids, not
recitation or tajwid rulings. The final clause pass only divides complete
sentences where all source links remain contiguous and unambiguous.

The reader, translation voice, copy/share text, and local search use the same
edition. Search also includes a local Roman-Hindi shadow; that search text never
replaces the displayed Devanagari. Quran text and translation require no network
request. Existing user-requested recitation downloads keep their separate audio
behavior.

## Editable and generated data

| Location | Purpose |
| --- | --- |
| `source-vault/easy-hindi/surah-002.json` through `surah-030.json` | Editable original Hindi, source ranges, manually authored alignments, summaries, glossary notes, and documented interpretation choices. One ayah per line. |
| `app/src/main/assets/easy-hindi/002.json` through `030.json` | Compact Android runtime files, generated from the editable data. |
| `app/src/main/assets/fatiha-hindi.json` | Existing accepted Al-Fatihah runtime asset, unchanged by this expansion. |
| `data/easy-hindi/001.json` through `030.json` | Expanded JSON with canonical Arabic, Hindi tokens, link IDs, colors, base/context meanings, and teaching notes. |
| `data/easy-hindi/manifest.json` | Coverage, source/runtime SHA-256 values, edition identity, and review status. |
| `docs/easy-hindi-reviews/` | Dated source, language, and integration review records. |

`tools/build_content.py` includes this pack in the normal offline build. To
rebuild only this layer, run:

```sh
python3 tools/build_easy_hindi.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
```

`tools/check.py` additionally verifies the exact shipped runtime bytes, source
hashes, all expanded exports, all canonical word ranges, and agreement between
runtime and export paragraphs. The normal Android/CI path runs these gates.
All twenty-nine editable surahs must pass before the builder promotes any output file; the
runtime manifest is written last. Runtime surah loads check SHA-256 and complete
coverage before use. An invalid surah falls back to the preserved source edition.

## Link schema

An expanded ayah contains `ref`, `fullAyahEasy`, `teacherSummary`, and `clauses`.
Each clause has `clauseId`, `connector`, `clauseHindi`, `startWord`, `endWord`,
`arTokens`, and `hiTokens`. Arabic tokens preserve the canonical Tanzil spelling.

For an ordinary single-word link, `arTokens[].id` and `hiTokens[].linkId` are
the same `wN` ID, and both colors match. IDs are scoped to their ayah. Android
resolves the same one-based body positions through its stable
`Q:surah:ayah:W:position` IDs. Prefatory Bismillah words are outside the body
coordinate sequence except in Al-Fatihah; At-Tawbah has no prefatory Bismillah.

For a necessary phrase link, Arabic tokens share a `groupId` such as `g3_4`.
The Hindi span points to that group and lists its `wordIds`. `groupMeaning` is
the phrase meaning. `meaningScope: aligned_phrase` states explicitly that the
provided context meaning belongs to the group; it is not falsely presented as
the individual meaning of every Arabic word. An independently supplied
word-specific context meaning uses `meaningScope: word` instead. A null Hindi
`linkId` denotes supplied grammar, punctuation or explicitly documented contextual wording.

Base meanings come from a small contextual lexicon or an explicit editorial
override; otherwise the selected local meaning is retained. `baseMeaningScope`
separately distinguishes a word from an `aligned_phrase`, and
`baseMeaningSource` identifies `editorial`, `lexicon`, `local_context`, or
`aligned_phrase` data. A phrase fallback must never be taught as a dictionary
meaning of its individual members. Local notes explain that word or phrase.
They do not copy the whole ayah summary onto every word. Unknown meanings are
not filled by word position in a different translation.

## Sources and review

The Hindi is an independently authored Aaris reading layer. Arabic and the
existing archived editions are unchanged. Jalandhari is a reading reference,
alongside the canonical Arabic and other installed comparison translations;
the new text is not labeled as his translation. Detailed source identities,
licenses, upstream token gaps, and authoring rules are recorded in
`easy-hindi-source-provenance.md`.

Review input snapshots identify the intermediate files inspected at the time of
each pass. The generated manifest separately pins the final editable source and
runtime bytes after all accepted corrections are combined.

Review checks focus on negation, quantities, speaker changes, conditions,
exceptions, imagery, and natural Hindi. Where established readings differ,
`editorialNotes` records the selected interpretation. The main paragraph stays
free of brackets and footnote numbers; necessary explanations belong in local
notes. Mechanical validation establishes structural integrity, not infallible
religious interpretation. The review records describe AI source comparison and
independent AI review; no human scholarly certification is claimed.

The 11–20 extension keeps the accepted 1–10 source, runtime, and expanded ayah
files byte-for-byte unchanged. Its review records distinguish initial drafting,
independent source comparison, Hindi language review, and the final review of
every Hindi paragraph and summary with targeted source rereads. Source comparison
also records a duplicated passage in the electronic Jalandhari text of 11:108;
that reference file is preserved, while the original Hindi follows the canonical
Arabic ayah. Contextual word-meaning overrides identify human masters in Yusuf
where the Arabic word normally translated as “Rab” refers to a person.

The 21–30 extension preserves every accepted 1–20 editable, runtime and expanded
ayah file. Ta-Ha 20:1–135 was independently reread as the continuity check for
the requested 20–30 range. The new coverage ends at Ar-Rum 30:60; the next
untranslated ayah in this independent edition is Luqman 31:1.

Three separate agents perform source comparison, Hindi editing, and independent
error review. Source-based drafting was shared to keep the work moving; a
draft author's own pass is identified separately from independent review.
The `21-30-*.json` records identify each stage's actual coordinates, findings
and reviewed hashes. Final integration records and generated manifests pin the
combined release. A fresh retrieval of the complete Jalandhari edition on
2026-12-04 matched the archived text at every requested 20–30 coordinate.
That match does not imply the electronic Urdu has no omissions: recorded
differences are resolved against the canonical Arabic without modifying the
reference archive or attributing the new Hindi to Jalandhari.
