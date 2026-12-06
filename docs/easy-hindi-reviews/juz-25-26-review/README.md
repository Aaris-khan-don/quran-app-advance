# Para 25–26: Arabic/Hindi and native reader audit

Review date: **2026-12-06**. This review covers the app's authored easy-Hindi
translation, every Arabic word's learning meaning and note, both directions of
Arabic/Hindi selection, and the reader's precise Hindi touch route.

**Review integration status:** all **441 ayahs** have a review record, including
Surah 47, and the final independent fixture sets are integrated. The source
comparison below is against baseline commit
`baf5c01bc8aa9f0ffd1673d3ff5fe90ae997964c`.
**Execution, build, PR and post-merge verification remain pending in the status
table below.** Local checkpoints are not a claim that the complete final
branch, PR or merged `main` has passed.

## Scope comes from the app's Tanzil data

The start coordinates were read from
[`QuranData.Juz`](../../../source-vault/tanzil/quran-data.js). The end of each para
is the last canonical row before the next start, found by streaming
[`quran-uthmani.txt`](../../../source-vault/tanzil/quran-uthmani.txt). The native
`verifyTanzilJuz` helper derives the boundaries the same way and checks the
expected counts before touching the reader.

| Para | First ayah | Last ayah | Next para starts | Ayahs | Arabic body words | Opening Bismillah words | Widths |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| 25 | 41:47 | 45:37 | 46:1 | 246 | 2,668 | 16 | 360 and 510 px |
| 26 | 46:1 | 51:30 | 51:31 | 195 | 2,612 | 24 | 360 and 510 px |
| Canonical target total | 41:47 | 51:30 | — | 441 | 5,280 | 40 | Both widths |

These canonical scope counts were independently matched against all **441
unique per-ayah ledger records**, with no missing, duplicate or extra ayah.
Para 25 contains 41:47–54 and all of Surahs 42–45. Para 26 contains all of
Surahs 46–50 and 51:1–30. Surah 41 before 41:47 and Surah 51 after 51:30 are
outside the language-edit scope.

The unnumbered Bismillah is handled separately from numbered ayah words.
Surahs 42–45 contribute four openings to Para 25; Surahs 46–51 contribute six
to Para 26. Their four words keep `:B:` identities, while numbered ayah words
keep `:W:` identities. The original canonical Arabic and attributed translation
archives remain the comparison sources, not editable versions of this review.

## How the language was reviewed

Para 25 was reviewed before starting Para 26. Within each para, reviewers read
bounded surah/ayah batches rather than opening the full large generated Quran
file. Canonical rows were streamed; archived translations were streamed to the
requested surah before decoding that surah's entries.

For every assigned ayah the review included the Arabic sentence, the complete
authored Hindi, nearby context, every Arabic word's base meaning, context meaning
and teacher note, every Hindi fragment owner, and every retained phrase group's
members. This is recorded per ayah in the review files. Structural checks were
run after those language decisions; passing a schema check was not used as a
substitute for reading an ayah.

The comparison material was Tanzil Arabic, the archived Jalandhari Urdu,
Al-Omari Hindi and Saheeh English editions, with targeted original Arabic
Ibn Kathir, Al-Tabari and Quranic Arabic Corpus checks. The individual reports
state which comparison passages and primary sources were actually consulted;
coverage of a reference edition should be taken from that report rather than
assumed identical across reviewers. These are AI editorial review records, not
a claim of independent human scholarly certification.

| Review record | Assigned ayahs | Body words | Source rows changed | Complete Hindi sentences changed |
| --- | ---: | ---: | ---: | ---: |
| [Para 25 A](j25-a-review.json): 41:47–54; 42:1–53 | 61 | 1,004 | 52 | 12 |
| [Para 25 B](j25-b-review.json): 43:1–89 | 89 | 830 | 52 | 4 |
| [Para 25 C](j25-c-review.json): 44:1–45:37 | 96 | 834 | 60 | 8 |
| [Para 26 A](j26-a-review.json): 46:1–35 | 35 | 643 | 31 | 7 |
| [Para 26 root](j26-root-review.json): 47:1–38 | 38 | 539 | 34 | 8 |
| [Para 26 B](j26-b-review.json): 48:1–49:18 | 47 | 907 | 39 | 5 |
| [Para 26 C](j26-c-review.json): 50:1–51:30 | 75 | 523 | 47 | 8 |
| Final integrated review | **441** | **5,280** | **315** | **52** |

The changed-row and paragraph counts above were independently recomputed from
the actual final source files against `HEAD`, one surah at a time. A changed
source row includes a link, note, meaning or sentence change. A changed Hindi
paragraph means the exact `fullAyahEasy` text changed, including spacing or
wording corrections; it is not a count of translation errors.

The [final scope and input snapshot](quran-final-scope.json) records the
before/after source hashes, exact changed ayah lists, paragraph text changes,
all fixture hashes and **104 final source/generated/reader/test input hashes**.
It also verifies all 113 authored surah source files: the 11 reviewed files
contain the intended edits, while the other **102 files are byte-identical**
to the baseline. Within the two partially reviewed files, **41:1–46** and
**51:31–60** are unchanged both as parsed rows and as raw ayah JSON bytes.
Canonical Tanzil files and attributed translation archives are unchanged.

| Scope | Source ayahs changed | Hindi paragraphs changed | Phrase groups before → after | Group members before → after | Substantive unlinked fragments before → after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Para 25 | 164 | 24 | 136 → 32 | 311 → 64 | 64 → 0 |
| Para 26 | 151 | 28 | 102 → 27 | 266 → 55 | 92 → 0 |
| Both paras | **315** | **52** | **238 → 59** | **577 → 119** | **156 → 0** |

The seven changed Surah 46 paragraphs also received an independent second
reading. Their prose was approved; two word-owner refinements were identified
and then independently read back after correction: **कामों** belongs to the
work verb at 46:14 word 9, and **एक** belongs to the day noun at 46:21 word 24.
The [cross-review receipt](j26-b-cross-review-a.json) records both as resolved
and identifies the final Surah 46 source hash.

## Examples of language and word-meaning corrections

These examples explain why edits were needed; the per-ayah ledgers are the
complete record, including ayahs where no correction was necessary.

| Ayah | Finding and correction |
| --- | --- |
| 42:51 | **عَلِىٌّ** is the adjective “सबसे ऊँचा” here. Its popup previously used the preposition meaning “पर”. The base, context and note now identify the adjective. |
| 43:26; 43:30 | The emphasis of **إِنَّ** had disappeared from the main Hindi. “बेशक” is restored and linked to its actual Arabic word. |
| 43:32 | **سُخْرِيًّا** is explained in the local service/use sense, with a note distinguishing that sense from mockery. |
| 43:38 | **بُعْدَ** denotes distance here; the popup incorrectly offered “बाद”, a time relation. It now gives the distance meaning, and the “बीच” relation is shared correctly by both parties. |
| 44:5 | “हमारे पास से हुक्म होकर” was an awkward incomplete construction. The Hindi now reads “यह हमारी ओर से हुक्म है”; sending messengers is explained as the contextual sense of the following clause. |
| 46:17 | **أَتَعِدَانِنِىٓ** includes a question, two addressees and promising to the speaker. “क्या तुम मुझे यह बताते हो” omitted the promise and dual force; it becomes “क्या तुम दोनों मुझसे वादा करते हो”. |
| 46:16; 46:23 | Broad acceptance/reward and “जिसके साथ मैं भेजा गया हूँ” groups hid separate Arabic meanings. The relative, verb, pronoun and relation now have their own selections and learning meanings. |
| 46:32 | The literal “अल्लाह को बेबस कर देने वाला नहीं” is now the natural contextual Hindi “अल्लाह की पकड़ से बच नहीं सकता”. The original literal base remains in the learning note, and “सिवा” selects **دُونِهِۦٓ**, not the neighboring **مِن**. |
| 46:35 | A six-word group made negation, staying, exception, a moment, its relation and daytime all open the same long meaning. The sentence now uses “दिन की एक घड़ी ही रहे थे”; each component is separate, with **لَمْ / إِلَّا** sharing only “ही”. |
| 48:29 | The plant-growth comparison used “खेती” with an awkward thickening/stems description. “पौधे” and matching Hindi gender make the image clear. The stem meaning is distinguished from a misleading market homograph. |
| 49:14 | “तुम्हारे लिए तुम्हारे कामों में से कुछ भी कम नहीं करेगा” obscured the intended reward sense. The sentence now says “तुम्हारे कामों के बदले में कुछ भी कम नहीं करेगा”, with a note identifying the contextual expansion. |
| 50:32–33 | Returning to Allah and keeping the covenant were too vague as “पलटकर आने वाले” and “हिफ़ाज़त करने वाले”. The existing interpretation is now expressed in clear Hindi and attached to the relevant words. |

Targeted primary references include
[Al-Tabari on 46:17](https://quran.ksu.edu.sa/tafseer/tabary/sura46-aya17.html),
[Ibn Kathir on 43:32](https://quran.ksu.edu.sa/tafseer/katheer/sura43-aya32.html),
[the Arabic Corpus on 43:38](https://corpus.quran.com/wordbyword.jsp?chapter=43&verse=38),
[Al-Tabari on 46:32](https://quran.ksu.edu.sa/tafseer/tabary/sura46-aya32.html),
[Ibn Kathir on 46:35](https://quran.ksu.edu.sa/tafseer/katheer/sura46-aya35.html),
[Al-Tabari on 48:29](https://quran.ksu.edu.sa/tafseer/tabary/sura48-aya29.html),
[Ibn Kathir on 49:14](https://quran.ksu.edu.sa/tafseer/katheer/sura49-aya14.html)
and [Ibn Kathir on 50:32](https://quran.ksu.edu.sa/tafseer/katheer/sura50-aya32.html).

Defensible existing interpretations were retained. For example, 42:23 keeps
the selected kinship reading with the alternative noted; 46:31 keeps the
partitive **مِن** interpretation with its grammatical alternative explained.
Idioms retain each member's literal base plus a short explanation of the whole
expression. An implied Hindi subject or connective is documented as a contextual
completion rather than represented as an invented Arabic token.

## Precise Hindi touch bug: reproduction and fix

The earlier `QuranText.useHindiWordTouches` range ended at **41:46**, immediately
before Para 25. Consequently the reviewed glyph-bound Hindi touch handler was
not installed for Para 25 or 26, leaving short fragments vulnerable to a
neighboring caret target.

The negative control uses the production reader and packaged text at **41:47**.
At **360 px**, in the collapsed layout, tapping **“से”** in **“अपने खोलों से”**
must select **مِنْ**, `Q:41:47:W:9`. With the original route it selected
`Q:41:47:W:10`, the neighboring noun. The assertion failure records exactly
that mismatch in the local baseline run.

The fix in [QuranText.java](../../../app/src/main/java/com/aaris/quran/QuranText.java)
extends the existing precise handler through the actual end of Para 26,
**51:30**. The preceding reviewed ranges still use that handler, while **51:31**
and later ayahs keep their previous routing. The new boundary test checks both
sides of the changed scope, including 41:46/41:47 and 51:30/51:31.

The focused test repeats taps and holds at both widths in collapsed and expanded
layouts. Each Hindi gesture must generate **one fresh callback** with the
expected word and tap/hold identity; a previous selection used to expand the
layout cannot satisfy the assertion. The painted Hindi fragment, Arabic
underline and hold-to-pin state are checked as well.

## Independent expectations and runtime consistency

The four fixture files have different responsibilities:

| Fixture | Independent expectation |
| --- | --- |
| [literal-cases.json](literal-cases.json) | The complete set of selected Hindi meaning characters for an Arabic word, described with unique literal anchors. Every disjoint and legitimately shared fragment is included. A matching subset is insufficient. |
| [reverse-cases.json](reverse-cases.json) | The expected Arabic word for a specific Hindi word, suffix or case marker. The expected identity is authored independently of the production owner array. |
| [note-cases.json](note-cases.json) | Explicit base, context and a required note excerpt, checked in exported data and the actual visible reader popup. |
| [base-cases.json](base-cases.json) | Independent base-only expectations, kept separate from full context/note cases. |

The final integrated fixture counts, recomputed from the four integrated JSON
arrays after the anchor refinements, are:

| Scope | Complete literal selections | Reverse targets | Full base/context/note cases | Base-only cases |
| --- | ---: | ---: | ---: | ---: |
| Para 25 | 365 | 71 | 42 | 181 |
| Para 26 | 439 | 171 | 146 | 129 |
| Total | **804** | **242** | **188** | **310** |

These categories overlap by ayah/word and should not be added to claim that
many distinct Quran words. The snapshot records each fixture file's SHA-256;
test execution results for those inputs are tracked separately below.

The full traversal verifies consistency for every Arabic word and every rendered
Hindi target. The independent fixtures additionally test whether selected
meanings and owners are the correct ones. Phrase members must retain individual
nonempty base/context/notes, and substantive Hindi owner-zero fragments fail.
For example, the Surah 46 edit reduces 31 phrase groups to six and removes all
28 substantive unowned fragments.

An additional data gate compares **every reviewed runtime popup** with its
expanded export: `baseMeaning`, `contextMeaning` and `teacherNote` must all
match. This catches a singleton override reaching the export while the compact
Android link still contains an old gloss. Source singleton glosses were kept
in sync with their reviewed overrides.

## Native testing and earlier-para regressions

[`ReaderHitTest.java`](../native-reader/ReaderHitTest.java) runs the production
reader classes through Robolectric **API 35** with **native text/graphics** and
the bundled Amiri Quran font. Tests send real `MotionEvent` gestures to laid-out
views. This is an Android simulation test, not a claim of a physical-device
test.

The Para 25 and Para 26 traversals derive their ranges from Tanzil and run at
**360 and 510 px**. Each checks every Arabic body word, opening word, Hindi
word/subword target, visible popup and note, plus both collapsed and expanded
Hindi layouts. Independent literal, reverse, base and note tests run at both
widths. Dedicated opening tests cover all ten Surah 42–51 Bismillahs, including
the genuinely shared “जो” and “है” pieces.

The final gate is the **entire `ReaderHitTest` suite**, including existing
earlier-para traversals, their literal/meaning examples, short-word touch and
hold regressions, Bismillah behavior, scope boundaries and fallback checks.
Earlier regression coverage is documented in the
[native harness README](../native-reader/README.md). A regression pass does not
mean those older paras received a new language audit in this change.

### Repeating the native suite

From the repository root, with JDK 17, Python and Maven available:

```sh
AUDIT_READER_WORK=$(mktemp -d /tmp/aaris-juz25-26-reader.XXXXXX)
python3 docs/easy-hindi-reviews/native-reader/prepare.py --repo "$PWD" --workdir "$AUDIT_READER_WORK"
mvn -B --no-transfer-progress -f "$AUDIT_READER_WORK/pom.xml" -Daaris.repo="$PWD" -Dtest=ReaderHitTest test
```

For the narrow reproduced bug, use
`-Dtest=ReaderHitTest#juzTwentyFiveShortHindiTapAndHoldKeepExactTarget`.
The full-suite command is the final regression gate. The prepared workspace
and Maven output belong outside the tracked source tree.

### Verified integration and final commit gates

[verification.json](verification.json) records the observed native/data results,
negative control, corrected legacy oracle and log digests. The exact source,
packaged data and test input hashes are in
[quran-final-scope.json](quran-final-scope.json).

| Check | Observed result |
| --- | --- |
| Original-route negative control | Failed as intended: 41:47 “से”, 360 px collapsed, expected W9 and selected W10. |
| Fixed short-touch, scope and opening checkpoint | Passed at both widths, including fresh tap/hold callbacks and visible selection. |
| Full Para 25 native traversal | Passed: 246 ayahs, 2,668 body targets, 16 opening targets and 5,737 Hindi targets per width; collapsed and expanded layouts. |
| Full Para 26 native traversal | Passed: 195 ayahs, 2,612 body targets, 24 opening targets and 5,755 Hindi targets per width; collapsed and expanded layouts. |
| Independent exact selection and reverse fixtures | All 804 complete literal cases and 242 reverse cases passed at both widths; 992 fresh reverse tap/hold checks per width in both layouts. |
| Actual visible popups | All 188 full note and 310 base-only expectations passed at both widths. |
| Ten separate Bismillah openings | 160 Arabic taps, 680 fresh Hindi tap/hold checks and 160 shared जो/है checks passed. |
| Hindi builder and structural validator | Passed for all 6,236 ayahs, with zero pending clauses. |
| Python Hindi/data suite | All 67 tests passed, including every reviewed word's runtime/export parity. |
| Existing native regressions | All 81 methods were exercised. 80 passed the first full run; its sole failure was the old 46:16 expectation described below. The corrected method passed its rerun. |

The previous 46:16 oracle assigned the past auxiliary **था** to the passive
promise verb as well as **كَانُوا**. The reviewed source correctly keeps **था**
on word 17 alone. The legacy method now asserts both exact targets separately:
word 17 selects **था**; word 18 selects the shared **वादा** and **उनसे किया जाता**.
Its rerun passes all 37 independent literal oracles. The analogous 43:72 oracle
also keeps **थे** on **كُنتُمْ**, with the work noun on **تَعْمَلُونَ**.
These are explicit semantic corrections, not relaxed selection assertions.

The final clean **81-method** run is the GitHub `reader-taps` job at the PR head.
The `verify` job must also pass content/reader checks, Lint, Debug APK, Release
APK and Release AAB before merge. The same workflow is required again on the
merged `main` commit. Commit-bound check results are available in
[GitHub Actions](https://github.com/sundamunda299-rok/quran-app-advance/actions/workflows/verify-offline-content.yml).

Independent static reviews are recorded in the cross-review files, including
[j26-c-technical-review.json](j26-c-technical-review.json). All 72 earlier Java
test methods remain, and nine focused methods were added. No earlier Python
test method was removed.

## Data, build and GitHub gates

The [Verify offline content workflow](../../../.github/workflows/verify-offline-content.yml)
contains two jobs: `reader-taps` runs the complete API 35 suite; `verify`
rebuilds and validates offline evidence, runs Hindi/data and host checks, then
packages Android artifacts and runs lint. The review-directory paths are
included in the workflow's PR and branch/main push filters.

The Hindi/content portion uses:

```sh
python3 tools/build_content.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
```

The workflow also runs the existing hadith preparation/build/runtime gates and
`tools/check.py`; they remain part of the repository's regression check.
Evidence generation runs with networking disabled after pinned host-test
dependencies are fetched and verified.

The Android steps run in separate JVM invocations so packaging the large
offline assets does not retain several copies simultaneously:

```sh
./gradlew --no-daemon --no-parallel --max-workers=1 --stacktrace :app:assembleDebug
./gradlew --no-daemon --no-parallel --max-workers=1 --stacktrace :app:assembleRelease
./gradlew --no-daemon --no-parallel --max-workers=1 --stacktrace :core:lint :app:lintDebug :app:lintRelease
./gradlew --no-daemon --no-parallel --max-workers=1 --stacktrace :app:bundleRelease
```

Completion requires the final generated content to match the reviewed sources,
a clean diff without temporary artifacts, successful checks for the exact PR
head, the authorized merge, and successful verification of the resulting
`main` commit. The table above must identify those commits and workflow runs;
a local checkpoint or an earlier branch SHA cannot stand in for the final
post-merge result.
