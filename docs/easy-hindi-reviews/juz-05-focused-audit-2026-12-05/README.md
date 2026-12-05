# Para 5: complete meaning and word-tap audit

Reviewed on 2026-12-05 against merged `main` at
`95b67fef0f83d72e354d18587353e4b4fa6b6454`.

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
requiring a main-sentence rewrite. All **6,112 ayahs outside Para 5** keep their
previous source, runtime and expanded data. Canonical Arabic and archived
comparison translations remain unchanged. Edition metadata is 1.3.8 and retains
the earlier focused Para 3 and Para 1 audit records.

## Reproduced touch defect

At **360 px**, tapping **से** inside **जिससे** in **4:24** selected
`Q:4:24:W:22` (**فَمَا / फिर जिस**) instead of
`Q:4:24:W:24` (**بِهِۦ / से**). The independently anchored negative regression
fails with that exact identity mismatch, with no setup errors.

The existing geometric Hindi touch handler had been enabled through Para 3.
The production change enables it additionally for **4:24–147 only**. It changes
no parsing, layout, Arabic text or other ayah's routing. Adjacent-range controls
check 4:23, 4:24, 4:147, 4:148, 3:92 and 3:93 against the baseline behavior.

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
source hashes and all targeted links.

The established interpretation choices at 4:24, 4:34, 4:43, 4:46, 4:85 and 4:127
are preserved with their existing explanations. Retained independent controls
also check context-specific meanings: **गवाह** at 4:41, **शहीद** at 4:69,
**मौजूद** at 4:72, **निकलो** at 4:94, and **क़दर करने वाला** at 4:147.

## Native verification

The final run uses production Android reader classes, packaged assets and the
bundled AmiriQuran font, Robolectric 4.16.1 native graphics, API 35, 48sp Arabic,
and actual `MotionEvent` touches.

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

Prepare a fresh harness using the native-reader instructions, then run:

```bash
mvn -f "$AARIS_NATIVE_WORK/pom.xml" -B \
  -Daaris.repo="$AARIS_REPO" \
  '-Dtest=ReaderHitTest#productionTapsForEveryJuzFiveWord+juzFiveAdjacentHindiPartsAndHoldKeepExactTargets+juzFiveRoutingKeepsNeighboringRangesUnchanged+reviewedJuzFiveLiteralTargetsKeepCompleteContext+juzFiveReviewedMeaningsStayVisibleOnTheirExactWords' \
  test
```

For the semantic negative, use those same compiled classes and copy the reviewed
fixture files into a data checkout of the pinned baseline, then point `aaris.repo`
at it and run `reviewedJuzFiveLiteralTargetsKeepCompleteContext`. For the routing
negative, compile the baseline `QuranText.java` and run the independently anchored
`juzFiveAdjacentHindiPartsAndHoldKeepExactTargets` method.

These are AI source reviews and automated native software tests, not human
scholarly certification or a physical-phone session. Observed full-scope widths
are 360 and 510 pixels; this does not claim every device, text-size setting or
gesture. Hashes establish reviewed input identity, not semantic infallibility.
