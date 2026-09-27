# Hadith translation audit — 2026-09-27

## Integrated coverage

The rebuilt source pack contains **34,194 English translations**, a net increase
of **1,491** over the baseline. Arabic remains 65,751 records. Coverage is partial:
31,557 installed records still lack English, including 24,666 Ahmad and 3,334 Darimi
records. Missing Hindi/Urdu is not counted as covered by an English fallback.

| Collection | Arabic records | English | Hindi | Urdu | Missing English |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bukhari | 7,008 | 6,800 | 824 | 773 | 208 |
| Muslim | 5,362 | 4,351 | 931 | 868 | 1,011 |
| Nasa'i | 5,662 | 5,476 | 67 | 61 | 186 |
| Abu Dawud | 4,590 | 4,178 | 264 | 241 | 412 |
| Tirmidhi | 3,891 | 3,654 | 206 | 187 | 237 |
| Ibn Majah | 4,332 | 4,296 | 103 | 93 | 36 |
| Muwatta Malik | 1,594 | 1,382 | 6 | 5 | 212 |
| Musnad Ahmad | 26,363 | 1,697 | 213 | 182 | 24,666 |
| Sunan al-Darimi | 3,367 | 33 | 21 | 18 | 3,334 |
| HadeethEnc, separate collection | 3,582 | 2,327 | 2,252 | 2,098 | 1,255 |
| **All installed records** | **65,751** | **34,194** | **4,887** | **4,526** | **31,557** |

New fallbacks installed: 1,323 Gurgutan Ahmad translations and 171 explicitly
labelled CTAN parallel-narration translations (159 Ahmad, 12 Darimi). Source
overlaps were skipped: 14 Gurgutan and 10 CTAN parallel rows. The CTAN parallel
lane preserves its original collection/reference and does not transfer grades.

All 18 unsafe HadeethEnc source/core attachments listed below are absent from the
final generated records, including after repeat/global linking. Existing English
fallbacks fill 14 of those records. Removing weak collision candidates also permits
two valid HadeethEnc links: local Bukhari 2499 → source 4792 and Muslim 591 → source
3105. Net Hindi/Urdu counts decrease by 16/13 because unsafe combined-source
translations were withheld. Muslim English decreases by one for the same reason;
this is a deliberate identity correction, not a source download failure.

Final data verification passed: `tools/check_hadith.py` reports `PASS`. Independent
read-only SQL queries reproduce every table count above, confirm 65,751 FTS rows,
zero duplicate hadith/language translations, and zero reinstalls of the 18 withheld
source/core pairs. The final SQLite has 43,607 translation rows across the three
languages and SHA-256
`c5df7a2a639922db3f3cd63d3bfda219dac0d9f755734aa1f5dc7dfcbc971b0f`.
Android packaging/lint results are separate from these content checks.

## Final Android verification

The implementation was merged through PR #22 as
`2f70e9dcef270462e6fcc6caeaace9babcf77ec9`. Its source tree matches the locally
verified tree `1487a30a999f0a33ee5754d40de545c65b296f98`.

| Gate | Result |
| --- | --- |
| Full Hadith prepare/build/integrity/search | PASS |
| Production HadithStore host runtime | PASS; 22 source/collection cases, language fallback, multilingual search, pagination and cancellation |
| API 35 resource/Java compilation and 163 core checks | PASS |
| Offline debug APK packaging | PASS; 176,711,487 bytes |
| Offline release APK packaging | PASS; 148,277,755 bytes; unsigned |
| Core lint | PASS; 0 errors, 0 warnings |
| Debug and release lint | PASS; 0 errors and 62 warnings each |
| Packaged Hadith database | Both APKs match the SQLite SHA-256 above; no temporary database assets |

Packaging and lint used Gradle `--offline`, a 4 GiB heap and one worker, with
separate JVMs for debug, release and lint. The final packaging runs reused the
already rebuilt and hash-verified content outputs, excluding the two Hadith
preparation tasks; full source preparation, content generation, integrity and
runtime-search checks had passed separately. Build outputs were isolated from
workspace synchronization. Android/Gradle tool dependencies must be installed
before an offline build; Hadith source acquisition is never a normal build task.

The 62 app lint warnings were not individually classified against the baseline;
zero lint errors does not mean zero warnings. No physical-device or emulator
visual test, release signing, or store publication is claimed here.

The additional hosted check for the merged implementation is
[GitHub Actions run 36298931242](https://github.com/Aaris-khan/quran-app-advance/actions/runs/36298931242).
At this report checkpoint it was still running the network-disabled evidence
rebuild, with no failed step. Its eventual conclusion is available at that link;
the local results above do not imply that the hosted run has completed.

## Verified starting point

Baseline: repository commit `0905fdaf3fd0f2ef278d7299cbe0d7c4f36aec82`, before this
session's new acquisitions. Counts below are records with an installed translation,
not a count of translation files or claims that an entire collection is translated.

| Collection | Arabic records | English | Hindi | Urdu | Missing English |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bukhari | 7,008 | 6,800 | 828 | 775 | 208 |
| Muslim | 5,362 | 4,352 | 938 | 874 | 1,010 |
| Nasa'i | 5,662 | 5,476 | 67 | 61 | 186 |
| Abu Dawud | 4,590 | 4,178 | 264 | 241 | 412 |
| Tirmidhi | 3,891 | 3,654 | 208 | 189 | 237 |
| Ibn Majah | 4,332 | 4,296 | 104 | 94 | 36 |
| Muwatta Malik | 1,594 | 1,382 | 6 | 5 | 212 |
| Musnad Ahmad | 26,363 | 217 | 215 | 184 | 26,146 |
| Sunan al-Darimi | 3,367 | 21 | 21 | 18 | 3,346 |
| HadeethEnc, separate collection | 3,582 | 2,327 | 2,252 | 2,098 | 1,255 |
| **All installed records** | **65,751** | **32,703** | **4,903** | **4,539** | **33,048** |

The nine core collections contain 62,169 records and 30,376 English translations.
HadeethEnc is counted separately because its edition and narration boundaries differ;
its rows must not be described as additional unique narrations.

The existing fallback order is HadeethEnc, the official Sunnah repository sample
(Bukhari only), IslamHouse (Muslim only), then CTAN. CTAN contributes 24,128 installed
English fallbacks; its remaining 5,629 accepted rows overlap higher-priority English.
New acquisitions must fill gaps without replacing these translations.

## Reproduction

The baseline was generated entirely from checked-in source files, using a separate
temporary output directory:

```sh
python3 tools/prepare_open_hadith_data.py --output /tmp/aaris-baseline/source
python3 tools/build_hadith.py --source /tmp/aaris-baseline/source \
  --output /tmp/aaris-baseline/hadith.sqlite
```

Preparation and SQLite generation completed successfully and verified pinned plain/vocalized Arabic,
HadeethEnc workbooks, source hashes, and translation fallback precedence. The table
was independently counted from generated `records/*.jsonl`: each `type=hadith` row
contributes one Arabic record, and each installed `editorial_translations` language
contributes one translation. Independent read-only SQLite queries reproduced the
same counts: `integrity_check=ok`, no foreign-key violations, 65,751 FTS records,
42,145 translations, and no duplicate translation per hadith/language. No tracked
generated asset was changed by this audit.

## Actual Ahmad/Darimi acquisition blocker

Pinned source: `gurgutan/sunnah_ar_en_dataset`, revision
`a498ab95ef469a0573b7c8255882cfc90aeb5c3d`. The downloaded gzip matches SHA-256
`0f0fe24dde26c0f531cae220f5160865022cfd0d63acaf9a4166c6b55ef50a61`.

Direct inspection of the verified source establishes:

| Dataset collection | Source rows | Nonempty Arabic | Nonempty English | Nonempty English narrator |
| --- | ---: | ---: | ---: | ---: |
| Musnad Ahmad ibn Hanbal | 1,374 | 1,374 | 1,359 | 1,297 |
| Sunan al-Darimi | 3,406 | 3,406 | 0 | 0 |

Darimi rows have integer `book_id=9` and `book_title_en='Sunan al-Darimi'`.
The title/id selector recognizes them, but `hadith_text_en` is empty in every row.
The previous handoff's “selector bug” diagnosis was therefore incomplete: fixing
routing cannot acquire 3,406 English translations that this snapshot does not contain.
The acquisition must record Arabic-only source coverage explicitly and continue
with separately verified English sources. The source card's MIT declaration must
remain visible as source provenance; it is not evidence that every translation on
the internet is freely redistributable.

The new frozen snapshot accepts **1,337 Ahmad rows, all by unique complete
normalized Arabic equality**, and zero Darimi rows. Eight repeated Arabic identities
and 14 nonexact/split candidates were rejected. An independent audit compared every
accepted English body, Arabic source, narrator field, and UID to the exact original
dataset line, then checked unique Arabic equality across all 26,363 local Ahmad
records. Card, diagnostics, and translation file hashes also matched. Fourteen
accepted rows overlap existing Ahmad English; 1,323 fill previously untranslated
baseline records. These are acquisition counts; the final build determines installed
fallback counts after applying source priority.

## Identity and completeness limits

- Published translation text must remain tied to its source Arabic and source ID.
  Number-only cross-edition joins and generated replacement translations are not
  accepted as verified source translations.
- The shared `_best_collection_match` helper is a candidate matcher, not sufficient
  final proof by itself: its `exact` status can mean a contained span, and its lexical
  uniqueness rule has a high-coverage exception. New acquisition gates must inspect
  both directions of coverage, rival candidates, and source/core length before
  freezing a mapping. Ambiguous or split/merged records remain untranslated.
- Existing CTAN rows include lexical mappings, not only full normalized Arabic
  equality. For example, Bukhari source 1173 → local 1102 records source alignment
  coverage 0.57265. This is an audit flag, not proof of an incorrect narration.
  Existing accepted sources were preserved; the current task must not describe all
  mappings as byte-identical or independently retranslate them.
- Eighteen baseline HadeethEnc links have source alignment coverage below 58%.
  Crosswalk-backed links previously bypassed the minimum used for takhrij-only links.
  Actual examples require special care: local Ahmad 17020 / HadeethEnc 66541 adds a
  separate Mu'adh narration while omitting part of the local narration; local Muslim
  416 / HadeethEnc 3033 adds washing-related passages from another version; Bukhari
  5764 / HadeethEnc 4243 includes an additional greeting variant. These are related
  source variants, not complete one-to-one translations of the displayed Arabic.
  This revision applies the same 58% source-coverage floor to every cited-collection
  link and withholds these mappings. Source snapshots remain unchanged. The new
  `check_hadeethenc_link_identity.py` regression exercises the three real examples,
  confirms that repeat/global linking cannot re-add them, and retains a valid
  crosswalk-backed control (local Bukhari 9 / HadeethEnc 10101).
- Translation availability and search confidence are separate from hadith grading.
  A fallback must carry its own source attribution; it must not inherit another
  edition's grade merely because its wording matches.
- Missing English, Hindi, or Urdu remains missing. An English fallback can keep a
  reader useful when the selected language is unavailable, but must be labelled as
  English and must not inflate the selected language's coverage.

Neither the baseline nor the integrated totals mean every narration is translated.
Remaining gaps are disclosed above, and normal content builds remain network-free.

### Follow-up acquisition queue (not installed)

Five additional Ahmad candidates from the previously downloaded CTAN archive need
a separate narrowly scoped identity review: local Ahmad 6872 / Abu Dawud 517;
7623 / Muslim 1331; 19285 / Ibn Majah 2838; 20752 / Abu Dawud 2909; and
22294 / Muslim 3995. Preliminary inspection found the complete normalized target
Arabic as a source suffix, preceded only by a named outer-chain transmission.
They are not accepted by the current general parallel-narration gate and are not
included in the coverage totals. Review the full bilingual source, installed-source
overlap and uniqueness, and add targeted rejection regressions before proposing
any new acceptance rule. The old candidate records are retained in git object
`e1c3439fb2879147be93e911918f29b8847fb1c0` at
`source-vault/hadith/ctan-hadith/en-parallel-ahmad-darimi/translations.jsonl`.
No additional verified Darimi English source was established at this checkpoint.

## Baseline mappings withheld by the coverage correction

Numbers below use the pinned **local Open-Hadith-Data edition**, not a universal
numbering scheme. Every entry has an official HadeethEnc source ID and a retained
source snapshot; only its unsafe cross-edition attachment is withheld.

| Collection | Local record → HadeethEnc source ID |
| --- | --- |
| Bukhari | 334 → 3461; 1288 → 3103; 2533 → 5831; 3130 → 66294; 5764 → 4243 |
| Muslim | 164 → 2981; 416 → 3033; 875 → 4850; 926 → 3103; 1299 → 4177; 1397 → 10036; 4019 → 4243; 4682 → 65783 |
| Tirmidhi | 1023 → 58060; 3310 → 6093 |
| Ibn Majah | 3859 → 6093 |
| Ahmad | 17020 → 66541; 17401 → 4565 |

The affected baseline links contain 18 English, 18 Hindi, and 15 Urdu translations.
Existing accepted English snapshots can fill 14 of those records (one Sunnah sample,
five IslamHouse, eight CTAN). Local Muslim 164/416 and Ahmad 17020/17401 have no
existing English fallback. Final integrated counts above include the two newly
resolved collisions; available source rows are counted only when installed.
