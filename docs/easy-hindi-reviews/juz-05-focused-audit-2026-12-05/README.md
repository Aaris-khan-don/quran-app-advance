# Para 5: complete meaning and word-tap audit

Initially reviewed on 2026-12-05 against merged `main` at
`95b67fef0f83d72e354d18587353e4b4fa6b6454`. The approved Para 5 content was
published at `23b0aa16b9a9991658a3d40597e0f26ce4912368`.

Para 4 was then merged into `main` through PR #95. The current integration
preserves that newer main baseline,
`be03e5016c0f2157ac2596124aa7330d54e8510e`, while retaining every approved
Para 5 source, runtime and expanded row exactly. Historical review and negative
test evidence remains separate from the new integration evidence.

The scope is **only Para/Juz 5: An-Nisa 4:24–147**.

| Segment | Ayahs | Arabic body words |
| --- | ---: | ---: |
| 4:24–85 | 62 | 1,278 |
| 4:86–147 | 62 | 1,301 |
| Total | **124** | **2,579** |

This range contains no unnumbered opening Bismillah words.

## Result

The review reproduced one Hindi touch-routing defect and found incomplete
word selections and unclear standalone word meanings. Corrections affect
**40 ayahs**, **48 Arabic-word selection targets**, and **58 word meaning or
note records**. These categories overlap and must not be added together as a
count of distinct errors.

All 124 full Hindi sentences and teacher summaries remain unchanged, as do the
authored clause sentences, source clause ranges, existing explicit notes and
interpretation choices. The review found no sufficiently supported defect
requiring a main-sentence rewrite. All **6,112 ayahs outside Para 5** retain their
source, runtime and expanded data from the newer main baseline `be03e501…`,
including the merged Para 4 corrections. Canonical Arabic and archived
comparison translations remain unchanged. Edition metadata is **1.3.9** and
retains the earlier focused Para 4, Para 3 and Para 1 audit records.

## Reproduced touch defect

At **360 px**, tapping **से** inside **जिससे** in **4:24** selected
`Q:4:24:W:22` (**فَمَا / फिर जिस**) instead of
`Q:4:24:W:24` (**بِهِۦ / से**). The independently anchored negative regression
fails with that exact identity mismatch, with no setup errors.

At the original review baseline, the existing geometric Hindi touch handler
had been enabled through Para 3. The initial correction additionally enabled
**4:24–147**. After integrating Para 4, the combined gate covers surahs 1–3 and
An-Nisa through 4:147. Relative to the newer main baseline, only **4:24–147**
gains the handler; the already merged Para 4 routing remains enabled. No parser,
layout or Arabic text changes are involved. Updated adjacent-range controls
retain the enabled state at 3:92, 3:93 and 4:23, check Para 5 at 4:24 and 4:147,
and keep 4:148 outside the handler.

The same regression passes with the change at **360 and 510 px**, in collapsed
and expanded layouts. It checks the separate identities and exact painted
letters for **जिस** and **से**, their visible meanings, neighboring whitespace,
real held touches, pinned selection and the details action. The complete Para 5
traversal also passed on original assets after only this routing correction,
separating the runtime defect from subsequent editorial corrections.

## Representative meaning and selection corrections

References identify `surah:ayah:Arabic-word-number`. Hindi can express two
Arabic words through one shared phrase or written word; those relationships
retain deterministic primary ownership for reverse Hindi taps.

| Reference | Correction |
| --- | --- |
| 4:28:5 | Distinguish the base **तुम पर से** for عَنكُمْ from the idiomatic Hindi possessive **तुम्हारा** in the burden expression. |
| 4:29:17 | Complete **जानें … लो** instead of teaching only **लो**. The separate negative **मत** and original object remain on their own owners. |
| 4:43:42–43 | Complete the shared **अपने** and **पर** in the face/hand expressions. |
| 4:47:22 | Restore **हमने अपनी रहमत से दूर किया था** instead of the empty standalone **किया था**, explaining the Hindi ellipsis. |
| 4:60:28 | Complete **उन्हें भटकाकर ले जाए**, retaining the lexical action of misleading. |
| 4:64:1 | Preserve the negative base **और नहीं** and explain its contribution with إِلَّا to the Hindi exclusive-purpose expression **इसीलिए**. |
| 4:73:10,14,16 | Complete the shared **बीच**, **मैं**, and **कामयाबी** in their respective relations and predicates. |
| 4:85:2,10 | Complete both separate occurrences of **सिफारिश करे** instead of **करे**, keeping good and bad recommendation clauses distinct. |
| 4:86:2 | Complete **तुम्हें सलाम किया जाए** with the shared greeting noun. |
| 4:90:7; 4:92:38 | Include the single written **बीच** in both coordinated between-relations. |
| 4:95:13,18 | Include **लगाकर** in both wealth phrases without taking the adjacent **जान** noun. |
| 4:104:18 | Restore **उम्मीद** to **वे … रखते**, while leaving the separate negative on لَا. |
| 4:119:19 | Restore **नुकसान में** to **वह … पड़ गया**. |
| 4:122:18 | Complete the contextual Hindi predicate **बढ़कर सच्ची … कह सकता है**, with the separate lexical base **ज़्यादा सच्चा** and a note explaining the Hindi construction. |
| 4:127:18 | Use the natural standalone meaning **तुम उन्हें देते**, while the original sentence's relative form **जिन्हें** is correctly shared in its highlight. |
| 4:128:13 | Complete **सुलह कर लें** and explain the dual subject. |
| 4:142:13; 4:146:7 | Clarify the specific senses **दिखावा करते हैं** and **और नीयत ख़ालिस कर लें** while keeping their correct existing highlights. |

Additional corrections complete written actors, pronominal objects, possessives
and shared prepositions. At 4:91 and 4:141, repeated Hindi negatives remain
highlighted in their respective clauses, but the popup now teaches **नहीं** or
**क्या नहीं**, with an explanation, instead of concatenations such as
**न न न** and **क्या नहीं नहीं**.

The [complete correction record](corrections.json) includes every changed word's
before/after selected fragments, meaning/note fields and rationale. Fragment
order follows the displayed sentence; discontinuous highlights are not rewritten
sentences. No previously selected meaningful character is removed by this pass.

## Source review and independent checks

Two AI reviewers read the two complete 62-ayah segments, including canonical
Arabic, main Hindi, every summary, every compiled word/base/context meaning and
note, phrase groups, and Hindi primary/shared ownership. Both complete segments
were compared with the stored **Hindi Omari** and **English Saheeh** editions.
Fifteen first-half passages received additional **Jalandhari Urdu** comparison.
Repeated generic note templates were deduplicated in reading views.

The integrating reviewer read all 124 main Arabic/Hindi/summary/Saheeh passages
and adjudicated every proposed correction. Each set of corrections then received
independent review by the other reviewer, including all changed full passages,
exact literal expectations, popup expectations and existing-note retention.
No unresolved semantic concern remained. [Cross-review decisions](cross-review.json)
record the final approved row hashes; this does not claim a second full reading
of untouched ayahs by each cross-reviewer.

Primary inputs are unchanged repository snapshots of Tanzil Uthmani 1.1,
QuranEnc Hindi Omari and English Saheeh, with targeted Jalandhari comparison.
Morphology checks include Quranic Arabic Corpus
[4:47:22](https://corpus.quran.com/wordmorphology.jsp?location=(4:47:22)),
[4:60:28](https://corpus.quran.com/wordmorphology.jsp?location=(4:60:28)),
[4:64:1](https://corpus.quran.com/wordmorphology.jsp?location=(4:64:1)),
[4:85:2](https://corpus.quran.com/wordmorphology.jsp?location=(4:85:2)),
[4:104:18](https://corpus.quran.com/wordmorphology.jsp?location=(4:104:18)),
[4:119:19](https://corpus.quran.com/wordmorphology.jsp?location=(4:119:19)),
[4:128:13](https://corpus.quran.com/wordmorphology.jsp?location=(4:128:13)),
[4:142:13](https://corpus.quran.com/wordmorphology.jsp?location=(4:142:13)) and
[4:146:7](https://corpus.quran.com/wordmorphology.jsp?location=(4:146:7)).
The [reading log](reading-log.json) contains complete coverage, final row hashes,
source hashes and all targeted links. Its source-file hashes, the correction
record and the original cross-review describe the initial Para 5 review. Those
historical records are unchanged. Whole-surah source/runtime/export files now
also contain the merged Para 4 changes, so their current hashes are recorded
separately under `integration` in [verification.json](verification.json).

The established interpretation choices at 4:24, 4:34, 4:43, 4:46, 4:85 and 4:127
are preserved with their existing explanations. Retained independent controls
also check context-specific meanings: **गवाह** at 4:41, **शहीद** at 4:69,
**मौजूद** at 4:72, **निकलो** at 4:94, and **क़दर करने वाला** at 4:147.

## Original focused verification

The original five-method run at `23b0aa16…` used production Android reader
classes, packaged assets and the bundled AmiriQuran font, Robolectric 4.16.1
native graphics, API 35, 48sp Arabic, and actual `MotionEvent` touches. The table
below records that historical run; current merged-input results are recorded
in the following integration section.

| Check | Result |
| --- | --- |
| Complete Para 5 traversal at 360 px | 124 ayahs; 2,579 Arabic targets; 5,393 linked Hindi tokens passed |
| Complete Para 5 traversal at 510 px | Same complete coverage passed |
| Independent literal highlight expectations | **113 passed**, covering all 48 changed selections plus 65 retained or meaning-only controls |
| Independent visible meaning/note expectations | **71 passed**, covering all 58 changed meaning/note records, 8 preserved custom-note obligations and 5 retained context controls |
| Group-member meanings | All 6 existing individual member meanings verified in each full traversal |
| Adjacent Hindi pieces, whitespace, held touch and visible meaning | Passed at both widths in collapsed and expanded layouts |
| Final focused native suite | **5 methods; 0 failures, 0 errors, 0 skipped** |
| Hindi pack generation | 6,229 authored ayahs + 7 existing Fatiha ayahs passed |
| Structural validation | 0 missing ayahs; 0 pending clauses |
| Existing validator regressions | **51 tests passed** |
| Scope and provenance verifier | Source/runtime/export agree; 6,112 out-of-scope ayahs preserved |

Every Arabic target checks exact identity, painted Hindi selection, inline meaning
and contextual/member notes. Every reverse Hindi token checks its primary Arabic
owner, the owner's visible popup and teaching note. The independent literal and
popup fixtures were authored from source reading, rather than generated from
production mapping arrays. All final runtime, source, compiled-production, test
and fixture inputs were checked for immutability during the runs.

### Negative controls

The original touch route fails at **4:24:24**, incorrectly choosing **4:24:22**.
Using the final compiled classes and identical fixtures against the original
assets fails at **4:29:17**, where only **लो** is highlighted instead of
**जानें … लो**. Both failures are assertions with zero setup errors. Final
routing and final data pass their corresponding expectations. Negative controls
stop at the first failed case and do not count all original defects.

## Integration with the merged Para 4

The integration verifier pins the newer main baseline `be03e501…` for all
out-of-scope preservation checks. It also independently pins the approved
Para 5 commit `23b0aa16…` and requires every one of the 124 Para 5 rows in each
of the source, runtime and expanded layers to remain identical to that commit.
It checks all historical audit metadata, including the exact Para 4 record
copied from the newer main's latest audit.

The merged pack builds successfully, structural validation reports no missing
ayahs or pending clauses, and all 51 validator regressions pass. A separate
reviewer compared all three content layers: the 124 Para 5 rows retain the
approved content, and the other 6,112 ayahs retain the newer main content.
The fresh combined native suite passed **10 methods with 0 failures, 0 errors
and 0 skipped** on the merged inputs. Its results and current input hashes are
recorded separately under `integration` in [verification.json](verification.json).

| Current merged-input check | Result |
| --- | --- |
| Complete Para 4 traversal at both 360 and 510 px | 131 ayahs; 2,506 Arabic body words; 4 opening words; 5,530 linked Hindi tokens per width passed |
| Complete Para 5 traversal at both 360 and 510 px | 124 ayahs; 2,579 Arabic body words; 5,393 linked Hindi tokens per width passed |
| Independent literal expectations | **198 passed**: 85 Para 4 and 113 Para 5 |
| Independent visible meaning/note expectations | **82 passed**: 11 Para 4 and 71 Para 5 |
| Adjacent pieces, whitespace, held touches and range boundaries | Para 4 and Para 5 controls passed; the legacy 3:13 touch/hold regression also passed |
| Native input identity | All 128 captured asset/test/fixture inputs and 30 prepared production source inputs remained unchanged during the run |

The recorded compiled test-source hash matches the committed merged helper,
and the prepared production hashes include the final combined `QuranText.java`
gate. The scope verifier checks those current hashes again when it runs.

The top-level verification fields preserve the original run and negative
controls exactly as published at `23b0aa16…`. The default verifier checks that
those historical fields have not been rewritten, then checks the separate
current integration inputs and successful combined native run. Its optional
`--content-only` preparation mode reports `PASS_CONTENT_ONLY` and does not
claim native evidence has been recorded.

## Reproduction and evidence

- [Reading coverage and source identities](reading-log.json)
- [All correction records](corrections.json)
- [Independent cross-review decisions](cross-review.json)
- [Literal expectations](literal-cases.json)
- [Visible meaning and note expectations](meaning-cases.json)
- [Recorded verification and input hashes](verification.json)
- [Native harness preparation](../native-reader/README.md)

From the audited checkout:

```bash
python3 tools/build_easy_hindi.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
python3 docs/easy-hindi-reviews/juz-05-focused-audit-2026-12-05/verify.py
```

Prepare a fresh harness using the native-reader instructions, then run the
combined Para 4/5 suite and the retained Para 3 boundary regression:

```bash
mvn -f "$AARIS_NATIVE_WORK/pom.xml" -B \
  -Daaris.repo="$AARIS_REPO" \
  '-Dtest=ReaderHitTest#productionTapsForEveryJuzFourWord+juzFourHindiBoundaryTapsAndHoldKeepExactTargets+reviewedJuzFourLiteralTargetsKeepCompleteContext+juzFourReviewedBaseMeaningsStayVisibleOnTheirExactWords+productionTapsForEveryJuzFiveWord+juzFiveAdjacentHindiPartsAndHoldKeepExactTargets+juzFiveRoutingKeepsNeighboringRangesUnchanged+reviewedJuzFiveLiteralTargetsKeepCompleteContext+juzFiveReviewedMeaningsStayVisibleOnTheirExactWords+juzThreeAdjacentHindiPartsAndHoldKeepExactTargets' \
  test
```

To reproduce the historical negative evidence with its original inputs, use the
harness and fixtures from `23b0aa16…`. For the semantic negative, point those
compiled classes at a data checkout of the original baseline `95b67fe…`, with
the reviewed fixtures copied into it, and run
`reviewedJuzFiveLiteralTargetsKeepCompleteContext`. For the routing negative,
compile the original baseline's `QuranText.java` and run the independently
anchored `juzFiveAdjacentHindiPartsAndHoldKeepExactTargets` method. These
historical negative records do not claim a new run on the combined inputs.

These are AI source reviews and automated native software tests, not human
scholarly certification or a physical-phone session. Observed full-scope widths
are 360 and 510 pixels; this does not claim every device, text-size setting or
gesture. Hashes establish reviewed input identity, not semantic infallibility.
