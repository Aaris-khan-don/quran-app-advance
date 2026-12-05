# Para 3: complete reading and word-tap audit

Reviewed on 2026-12-05 against merged `main` at
`c876ecef7fcb630e6e3308dd47b3dc28da5ffca5`.

The scope is **only Para/Juz 3: Al-Baqarah 2:253–286 and Aal-Imran 3:1–92**.

| Segment | Ayahs | Numbered Arabic words |
| --- | ---: | ---: |
| 2:253–286 | 34 | 1,045 |
| 3:1–92 | 92 | 1,577 |
| Total | **126** | **2,622** |

The four unnumbered opening Bismillah words before 3:1 were also included in the
native reader traversal, with their separate opening identities.

## Result

The review found one reproducible Hindi touch-routing defect and incomplete or
misassigned Hindi selections. Corrections affect **24 ayahs**, **34 Arabic-word
selection targets**, and **38 word meaning or note records**. These categories
overlap and must not be added together as a number of distinct errors.

Every full Hindi sentence, teacher summary and authored clause sentence is
preserved exactly. The 6,110 ayahs outside Para 3 keep their existing data.
The canonical Arabic, fonts and archived comparison translations are unchanged.
Edition metadata is now 1.3.7 and retains the previous focused Para 1 audit.

### Reproduced screen-touch defect

At 510 px, touching **में** within **इसमें** in **3:13** selected
`Q:3:13:W:26` (**ذَٰلِكَ / इस**) instead of `Q:3:13:W:25` (**فِى / में**).
The existing geometric Hindi touch handler was enabled only through Para 2;
Para 3 still used the older nearest-caret link handler.

The single production Java change extends the existing geometric handler through
**3:92**. The same independently anchored regression fails with the old handler
and passes with this change. It checks both adjacent parts, exact highlighted
letters, neighboring whitespace, an actual held touch, and collapsed and
expanded layouts. The old data also passes the complete two-width traversal
after only this routing fix, isolating the touch defect from the content edits.

### Representative content corrections

References identify `surah:ayah:Arabic-word-number`. A displayed Hindi fragment
can be shared by multiple Arabic words; its primary reverse-tap owner remains
deterministic. A valid phrase group need not be forced into one-to-one words.

| Reference | Correction |
| --- | --- |
| 2:259:42 | Include the written **वे** in **वे … बदली हैं**. It previously had no Arabic tap owner. The separate negative remains on its own word. |
| 2:265:23 | Complete **तो हल्की फुहार ही काफ़ी है** and explain the implied predicate. |
| 2:266:14,16 | Give **कुछ** and **हो** their reviewed partitive and predicate owners. |
| 2:270:2,6 | Complete **तुम ख़र्च करो** and **तुम मन्नत मानो**, sharing the existing Hindi subject and lexical words. |
| 2:272:14; 3:19:6 | Share **सिर्फ़** or **ही** with the negative-exception expression; retain the literal negative meaning and explanatory note. |
| 2:282:52 | Include **गवाह** in **और … गवाह … बना लो**, without including the separate numeral **दो**. |
| 2:282:26,38 | Complete both separate occurrences of **जिस पर**, each anchored to its own debt clause. |
| 3:7:25 | Include the single written **मकसद** in the second coordinated seeking expression. |
| 3:8:10–11; 3:38:9–10 | Correctly distribute **अपनी ओर** and **से** between the locative expression and preposition. |
| 3:30:15,16,19 | Correct the mismatched clause particle: **لَوْ → काश**, **أَنَّ → कि**, and the predicate **दूरी … होती**. |
| 3:30:17; 3:64:8 | Include the shared **बीच** in both coordinated location relations. |
| 3:56:4 | Complete **मैं उन्हें … सज़ा … दूँगा**. |
| 3:91:15 | Include **देकर** in the ransom expression and explain its meaning. |

Further repairs complete written pronominal objects and possessives at 2:271,
2:275, 2:284, 2:286, 3:5, 3:7, 3:22, 3:29 and 3:55. Repeated words use specific
occurrence anchors; for example 3:29 uses the first **उसे**, referring to the
concealed or revealed thought, rather than the later **उसे जानता है**.

Word notes now distinguish **لَهَا** and **عَنَّا** from their idiomatic Hindi
renderings. At 2:286:6 the valid group **उसकी ताक़त से बढ़कर** remains selected,
while an added member meaning explains **وُسْعَهَا = उसकी ताक़त**. The previous
fallback was explicitly phrase-scoped; this is a more precise member explanation.
At 2:282 the correct Hindi roles **दूसरी → word 70** and **उसे → word 71** are
preserved, with literal bases and notes explaining the subject/object roles.

The [correction record](corrections.json) includes every affected source row,
before/after selected fragments, changed meanings and reasons. Fragment order
follows the displayed Hindi; a discontinuous selection is not a rewritten sentence.

## Review method and sources

Two AI reviewers read the two complete segments, including canonical Arabic,
full Hindi, teacher summaries, every word's base/context meaning, distinct notes,
phrase groups and primary/shared Hindi ownership. Repeated template notes were
deduplicated in reading views. The integrating reviewer read the complete main
text and adjudicated all proposed changes. Each segment's final corrections were
then cross-reviewed by the other reviewer; no unresolved issue was reported.

The complete scope was compared with the stored English Saheeh translation.
The Baqarah segment also received a complete stored Hindi Omari comparison.
The changed passages received additional source checks during cross-review.
The 3:13 interpretation was compared with stored Jalandhari, Omari and Junagarhi;
its existing main-text interpretation was retained.

Primary inputs are the unchanged repository snapshots:

- `source-vault/tanzil/quran-uthmani.txt` — Tanzil Uthmani 1.1.
- `source-vault/translations/english_saheeh.json` and `hindi_omari.json`.
- `source-vault/translations/urdu_jalandhari.json` and `urdu_junagarhi.json` for the noted additional comparisons.
- Quranic Arabic Corpus targeted checks, including [2:270:2](https://corpus.quran.com/wordmorphology.jsp?location=(2:270:2)), [2:282:52](https://corpus.quran.com/wordmorphology.jsp?location=(2:282:52)), [2:282:70](https://corpus.quran.com/wordmorphology.jsp?location=(2:282:70)), [2:282:71](https://corpus.quran.com/wordmorphology.jsp?location=(2:282:71)), [2:286:6](https://corpus.quran.com/wordmorphology.jsp?location=(2:286:6)), [3:7:25](https://corpus.quran.com/wordmorphology.jsp?location=(3:7:25)), [3:30:16](https://corpus.quran.com/wordmorphology.jsp?location=(3:30:16)), and [3:30:17](https://corpus.quran.com/wordmorphology.jsp?location=(3:30:17)).

## Native verification

The final run uses production Android reader classes, the packaged assets and
bundled AmiriQuran font, Robolectric 4.16.1 native graphics, API 35, 48sp Arabic
and real `MotionEvent` touches.

| Check | Result |
| --- | --- |
| Full Para 3 traversal at 360 px | 126 ayahs; 2,622 body + 4 opening Arabic targets; 5,719 linked Hindi tokens passed |
| Full Para 3 traversal at 510 px | Same complete coverage passed |
| Literal highlighted-letter expectations | 66 passed: all 34 changed selections plus 32 retained controls |
| Independent base/context examples | 5 passed, including the capacity member and the two witness roles |
| Adjacent Hindi pieces, whitespace and held touch | Passed in collapsed and expanded layouts at 3:13 |
| Final focused native run | 4 methods; 0 failures, 0 errors, 0 skipped |
| Hindi pack generation | 6,229 authored ayahs + 7 existing Fatiha ayahs passed |
| Structural validation | 0 missing ayahs; 0 pending clauses |
| Existing validator regressions | 51 tests passed |

The complete traversals check the exact selected Arabic identity in both
directions, painted Hindi spans, inline meanings and contextual/member notes.
The 66 literal expectations were independently written from the Arabic and Hindi
by the cross-reviewers, then checked against the final data. Their expected
characters were not generated from the mapping arrays.

### Negative controls

The original touch routing fails at **3:13:25**, selecting **3:13:26** instead.
Using the final literal-example method with the original assets fails at
**2:259:42**, where the selected text lacks **वे**. Both are assertion failures
with zero setup errors. The final data and routing pass those same expectations.
Each negative run stops at its first failed case; neither failure counts all
defects in the original data.

## Evidence and reproduction

- [Reading coverage and final row hashes](reading-log.json).
- [Complete correction records](corrections.json).
- [Independent literal expectations](literal-cases.json).
- [Recorded verification and input hashes](verification.json).
- [Native harness preparation](../native-reader/README.md).

From the audited checkout:

```bash
python3 tools/build_easy_hindi.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
python3 docs/easy-hindi-reviews/juz-03-focused-audit-2026-12-05/verify.py
```

Prepare a fresh native harness as described above, then run:

```bash
mvn -f "$AARIS_NATIVE_WORK/pom.xml" -B \
  -Daaris.repo="$AARIS_REPO" \
  '-Dtest=ReaderHitTest#productionTapsForEveryJuzThreeWord+reviewedJuzThreeLiteralTargetsKeepCompleteContext+juzThreeAdjacentHindiPartsAndHoldKeepExactTargets+juzThreeReviewedBaseMeaningsStayVisibleOnTheirExactWords' \
  test
```

The negative semantic control uses the same test source and points `aaris.repo`
at the recorded original data. The routing control compiles the original
`QuranText.java` and runs `juzThreeAdjacentHindiPartsAndHoldKeepExactTargets`.
The original baseline checkout used in that run has the same Git tree as the
recorded main merge commit.

These are AI source reviews and native software tests, not human scholarly
certification or a physical-phone session. The observed full-scope widths are
360 and 510 pixels; this evidence does not claim every device, text-size setting
or gesture. Hashes identify reviewed bytes and do not prove semantic correctness.
