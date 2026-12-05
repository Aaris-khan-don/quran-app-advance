# Para 4: complete meaning, context and word-tap audit

Reviewed on 2026-12-05 against merged `main` at
`95b67fef0f83d72e354d18587353e4b4fa6b6454`, which includes the Para 3 corrections.

Scope: **only Para/Juz 4 — Aal-Imran 3:93–200 and An-Nisa 4:1–23**.

| Segment | Ayahs | Numbered Arabic words |
| --- | ---: | ---: |
| 3:93–146 | 54 | 846 |
| 3:147–200 | 54 | 1,058 |
| 4:1–23 | 23 | 602 |
| Total | **131** | **2,506** |

The four unnumbered opening Bismillah words before 4:1 were also tested with
their separate opening identities.

## Result

Corrections affect **32 ayahs**, **41 Arabic-word highlight targets**, and
**51 word meaning or teaching-note records**. These categories overlap; they
are not separate counts of unique errors.

All full Hindi paragraphs, teacher summaries, clause sentences and canonical
Arabic remain unchanged. No clear full-paragraph mistranslation was found in
this pass. The **6,105 ayahs outside Para 4** retain their original data in the
editable source, Android assets and expanded exports. Edition metadata is
1.3.8 and preserves the previous focused Para 3 audit.

### Reproduced Hindi touch-routing defect

At 510 px, touching **तो** in **3:101** selected
`Q:3:101:W:11` (**يَعْتَصِم / मज़बूती से थाम ले**) instead of
`Q:3:101:W:13` (**فَقَدْ / तो सचमुच**).

Para 4 was still using the older nearest-caret Hindi handler. The production
change extends the existing geometric word-touch handler through **4:23**.
The focused regression uses literal Hindi anchors, exact Arabic IDs, actual
MotionEvent dispatch, neighboring whitespace, long press, collapsed/expanded
layouts and both 360/510 px widths. The original handler fails; the final handler
passes. Previously reviewed paras and Para 5 onward retain their existing route.

### Representative meaning and selection repairs

A Hindi fragment can legitimately express more than one Arabic word. Shared
ownership completes the corresponding Arabic selections while preserving one
deterministic primary owner for reverse Hindi taps. Phrase groups remain valid
where individual Hindi words cannot separately express the Arabic construction.

| Reference | Correction |
| --- | --- |
| 3:97:13,14,17 | Distinguish **हज करे**, the house references **उस घर / उसका**, and the complete **उस घर तक** for the preposition plus pronoun. |
| 3:101:3 | Explain literal **जबकि तुम** and share the written **तुम्हें** in the Hindi passive sentence. |
| 3:105:12; 3:106:9; 3:107:4 | Complete **उन्हीं के लिए** and both **जिनके चेहरे** selections. |
| 3:125:11,13–14 | Attach instrumental **से** to the **بِـ** prefix in **بِخَمْسَةِ**; retain the angels phrase group. |
| 3:147:10; 3:193:14 | Include **हमारे** in **हमारे गुनाह** and distinguish the separate beneficiary word **لَنَا**. |
| 3:151:8 | Explain **أَشْرَكُوا** as associating partners while preserving the valid full-sentence worship paraphrase. |
| 3:164:16 | Include the written/shared **उन्हें** in the teaching verb. |
| 3:171:2; 3:174:2; 3:179:29 | Complete the shared Hindi relations **पर**, **के साथ**, and **अल्लाह पर**. |
| 3:180:20,24 | Include the pronoun in **जिस … में**; teach **مِيرَاث** as **विरासत** and explain the existing paraphrase. |
| 3:185:6 | Select the complete **तुम्हें पूरा बदला दिया जाएगा**. |
| 3:186:12–13 | Give **से** to **وَمِنَ**, keeping the people/relative expression on its own word. |
| 3:187:11 | Include the written object **इसे** in **इसे छिपाना**. |
| 3:195:1–2 | Give **दुआ** to the response verb and explain **لَهُمْ** as **उनके लिए / उन्हें**, with the idiomatic contextual **उनकी**. |
| 4:4:11,13 | Complete the willing-consent phrase **अपनी खुशी से** and the shared final **से**. |
| 4:5:2–3 | Correct **हवाले … करो**: **हवाले** previously belonged to the recipient noun, leaving the giving verb as only **करो**. |
| 4:12:53,58,60 | Complete **विरासत हो**; make the already documented maternal-sibling interpretation visible in the individual brother/sister notes. |
| 4:18:13 | Include **मैंने** in **मैंने तौबा कर ली**. |
| 4:23:4–7,28,31–32 | Complete the shared possessives and **जिनके साथ**; group the auxiliary/main-verb construction with separate member explanations and separately owned negation. |

Other changes complete the shared actor or relation at 3:112, 3:172, 3:181,
4:13 and 4:14, and clarify literal versus idiomatic bases at 3:118, 3:134,
3:159 and 4:16. The full [correction record](corrections.json) includes original
and final source rows, exact selected fragments and changed meaning/note fields.
Fragments are listed in displayed Hindi order, not as a rewritten sentence.

## Semantic review

Three reviewers read disjoint complete segments, including every Arabic word,
base/context meaning, distinct note, phrase group, primary/shared ownership,
full Hindi, summary and clause note. Every ayah was compared with the stored
QuranEnc Hindi Omari and English Saheeh editions. The integrating reviewer also
read all main texts and summaries and reviewed every correction. Each segment's
corrections were then independently cross-reviewed by another segment reviewer.

The existing documented interpretations at **3:140**, **4:11**, and **4:12**
were checked and retained. No inheritance fraction, numerical alternative,
marriage condition or original Arabic wording was changed. The cross-review
also corrected ambiguous wording and five mixed-script Arabic labels in newly
written teaching notes before final generation.

Segment reviews and independent correction reviews:

- [3:93–146 review](imran-first-review.json) and [cross-review](imran-first-cross-review.json).
- [3:147–200 review](imran-second-review.json) and [cross-review](imran-second-cross-review.json).
- [4:1–23 review](nisa-review.json) and [cross-review](nisa-cross-review.json).

Primary inputs are the unchanged repository snapshots:

- `source-vault/tanzil/quran-uthmani.txt` — Tanzil Uthmani 1.1.
- `source-vault/translations/hindi_omari.json` and `english_saheeh.json`.
- `source-vault/translations/urdu_jalandhari.json` for the targeted 3:140 check.
- Quranic Arabic Corpus morphology, including [3:101:13](https://corpus.quran.com/wordmorphology.jsp?location=(3:101:13)), [3:125:11](https://corpus.quran.com/wordmorphology.jsp?location=(3:125:11)), [3:151:8](https://corpus.quran.com/wordmorphology.jsp?location=(3:151:8)), [3:195:1](https://corpus.quran.com/wordmorphology.jsp?location=(3:195:1)), [4:4:11](https://corpus.quran.com/wordmorphology.jsp?location=(4:4:11)), [4:5:2](https://corpus.quran.com/wordmorphology.jsp?location=(4:5:2)), and [4:23:31](https://corpus.quran.com/wordmorphology.jsp?location=(4:23:31)). Full targeted URLs are in the segment reports.

## Verification

The native harness uses production Android reader classes, packaged assets,
AmiriQuran font, Robolectric 4.16.1 native graphics, API 35 and actual touches.

| Check | Result |
| --- | --- |
| Full traversal at 360 px | 131 ayahs; 2,506 body + 4 opening Arabic targets; 5,530 linked Hindi targets |
| Full traversal at 510 px | Same complete coverage |
| Independently authored literal selection cases | 85, including every one of the 41 changed selections and 44 retained or meaning-only controls |
| Independent base/context display cases | 11, including both members of the new 4:23 phrase group |
| Focused boundary tap, whitespace and held touch | 3:101, collapsed/expanded layouts at both widths |
| Final focused native run | 4 methods; 0 failures, 0 errors, 0 skipped |
| Structural validator regressions | 51 passed |
| Scope preservation | 6,105 out-of-scope ayahs unchanged; all 113 runtime/source manifest hashes checked |

[verification.json](verification.json) records final method results, exact
input hashes, generation/validation results and negative controls. The full
traversal verifies both touch directions, exact Arabic identity, painted Hindi
spans, inline meanings and contextual/member notes. It verifies runtime/data
agreement; the source review and independent literal cases provide the semantic
checks.

The original handler fails the focused **3:101:13** test with word **11** selected.
The original semantic assets fail the new literal test at **3:97:13**, where
**उसका** was incorrectly included with the pilgrimage noun. Each negative run
stops at its first failure and is not a count of all original defects.

An initial route-only traversal reached its final assertion at 510 px but failed
an inherited test assumption that every scope already contained member notes
inside a phrase group. Original Para 4 had none. The traversal now checks every
available member note without imposing that unrelated baseline requirement;
the final separate base/context test explicitly checks both new 4:23 members.

## Reproduce

```bash
python3 tools/build_easy_hindi.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
python3 docs/easy-hindi-reviews/juz-04-focused-audit-2026-12-05/verify.py
```

Prepare a fresh harness using the [native harness instructions](../native-reader/README.md),
then run:

```bash
mvn -f "$AARIS_NATIVE_WORK/pom.xml" -B \
  -Daaris.repo="$AARIS_REPO" \
  '-Dtest=ReaderHitTest#productionTapsForEveryJuzFourWord+reviewedJuzFourLiteralTargetsKeepCompleteContext+juzFourHindiBoundaryTapsAndHoldKeepExactTargets+juzFourReviewedBaseMeaningsStayVisibleOnTheirExactWords' \
  test
```

The semantic negative control points the same test at the recorded baseline
assets and uses the new independent `literal-cases.json`. The routing negative
control compiles baseline `QuranText.java` with the focused test.

These are AI source reviews and native software tests, not human scholarly
certification or a physical-phone session. The tested layout widths are 360 and
510 px at 48sp Arabic; this does not cover every device, font or text size.
[Reading receipts](reading-log.json) identify the reviewed bytes and coverage;
hashes themselves do not prove semantic correctness.
