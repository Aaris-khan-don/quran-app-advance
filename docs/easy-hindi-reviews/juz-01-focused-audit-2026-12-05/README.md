# Para 1: complete reading and word-tap audit

Reviewed on 2026-12-05 against `main` at
`b5287df6c32da14fa4acc3375154fe736417b0af`.

The scope is **only Para/Juz 1: 1:1–1:7 and 2:1–2:141**, comprising
148 ayahs and 2,522 numbered-ayah Arabic words. The four unnumbered opening
Bismillah words before 2:1 were also included in the native tap checks.

## Result

The single assistant read the complete scope sequentially, including the Arabic,
the existing Aaris Hindi sentence, each word's selected Hindi fragments,
base/context meanings, notes and teacher summary. Repeated template notes were
deduplicated in the reading view; distinct contextual notes were read. The
[reading log](reading-log.json) records all 148 ayahs and their final export
hashes. It is a record of this review, not an independent second review.

Corrections affect **50 ayahs**, with **74 changed word selection targets** and
**75 changed word meaning or note records**. These categories overlap. They
should not be added together as a count of distinct errors. The fixes complete
missing predicates, pronouns, possessives and case markers, separate a few
overbroad selections, and clarify contextual meanings in the existing idiomatic
Hindi.

All original `fullAyahEasy` sentences, `teacherSummary` values and `clauseHindi`
sentences were preserved exactly. Fatiha needed no data change in this pass.
All **6,088 ayahs outside Para 1** retain their existing content and mappings.
The 145 Baqarah ayahs after 2:141 were compared at source, runtime and expanded
export levels. Other surah source/runtime/export files are unchanged. Only
manifest metadata and hashes describe the new audit/version, 1.3.6.

No production Java, UI, canonical Arabic or font changed. The existing reader's
shared-fragment and phrase-group behavior is used for these corrections.

## Representative corrections

References below identify `surah:ayah:Arabic-word-number`. The Hindi snippets
describe the selected text or popup gloss; punctuation is omitted where it does
not affect the example.

| Reference | Before | After and reason |
| --- | --- | --- |
| 2:13:11, آمَنَ | Only “की तरह” selected | “ईमान ले आएँ” is shared with the existing believing predicate. The note explains that the past belief expressed by Arabic is condensed into the Hindi comparison. The comparison word keeps “की तरह”. |
| 2:23:7–8 | Both words selected “अपने बंदे पर” | عَلَىٰ selects “पर”; عَبْدِنَا selects “अपने बंदे”. |
| 2:26:35 | وَمَا selected only “और” | It also shares “सिर्फ़” with the exception word. The base meaning remains “और नहीं”; the note explains the combined negative-exception construction. |
| 2:40:13 and 2:41:18 | “डरो” | “मुझसे डरो”, including the object expressed by the Arabic suffix. |
| 2:60:25, تَعْثَوْا | “फिरो” | “बिगाड़ फैलाते … फिरो”, completing the meaning of acting corruptly. The separate negative word retains “मत”. |
| 2:68:18, عَوَانٌ | “उम्र की हो” | “बीच की उम्र की हो”, retaining the middle-age qualification. |
| 2:96:16, هُوَ | Only “भी” | “इतनी उम्र मिलना भी”; the contextual note identifies the pronoun's reference to the extended lifespan. |
| 2:100:2, عَاهَدُوا | “वे … करते हैं” | “वे … वादा … करते हैं”, including the covenant predicate. |
| 2:108:7, سُئِلَ | “किए गए थे” | “सवाल … किए गए थे”, completing the passive questioning predicate. |
| 2:128:2 | Popup gloss “हम दोनों को बना बना” | “हम दोनों को बना”. Both original written occurrences of “बना” remain in the Hindi selection; the note explains the one Arabic verb's coordinated objects. |
| 2:137:6, بِهِ | “पर” | “जिस पर”, completing the preposition and pronominal reference. |
| 2:139:14, مُخْلِصُونَ | “सिर्फ़ अपना दीन रखते हैं” | “सिर्फ़ उसी के लिए अपना दीन रखते हैं”, including the devotion expressed in context. |

Further repairs share written “तू/वह”, “हम/तुम/वे”, “की/को”, “था/थे” and
possessive fragments with the words that require them. Valid multiword groups
and idiomatic sentences remain intact. A single Arabic word may select several
Hindi words, and a written Hindi fragment may belong to more than one Arabic
word. The Hindi sentence is not rewritten to force a one-to-one alignment.

Selections can be discontinuous. Joining their fragments for a diagnostic list
does not produce a new Hindi sentence: for example, a shared subject can occur
earlier than the conjunction attached to the tapped Arabic verb. The displayed
sentence keeps its original order, and the popup meaning is written as a
grammatical phrase. [Changed selections](changed-selections.json) lists all 74
before/after target changes; [corrections](corrections.json) preserves complete
before/after source rows and reasons for all 50 affected ayahs.

## Native reader verification

The tests use the production Android reader classes and packaged assets with
Robolectric 4.16.1 native graphics, Android API 35, the bundled AmiriQuran font,
48sp Arabic text, and actual `MotionEvent` taps.

| Check | Observed result |
| --- | --- |
| Complete traversal at 360 px | 148 ayahs, 2,522 body words and 4 opening words passed |
| Complete traversal at 510 px | 148 ayahs, 2,522 body words and 4 opening words passed |
| Literal Hindi selection examples | 89 passed, including all 74 changed selection targets and retained neighboring controls |
| Final native run | 8 methods passed; 0 failures, 0 errors, 0 skipped |
| Source build | 6,229 authored ayahs plus 7 existing Fatiha ayahs passed |
| Structural validation | 0 missing ayahs; 0 pending clauses |
| Validator regression suite | 51 tests passed |

The complete traversals check the exact Arabic word ID, actual painted Hindi
characters, inline meaning and contextual note for every word. Shared phrase
member meanings are checked too. These traversals establish agreement between
the data and renderer. The 89 literal examples supply separately written
expected Hindi characters and repeated-word anchors; the expectations are not
generated from the mapping arrays. They were authored by the same reviewing
assistant, not a second reviewer.

Focused cases also cover the last RTL glyph and adjacent whitespace, separate
opening/ayah identities, shared fragments and reverse Hindi selection,
malformed shared-owner rejection, and member notes remaining available after
switching selection direction.

### Negative control

The pre-fix assets passed the original complete traversal at 510 px. This shows
why runtime consistency alone is insufficient to establish semantic alignment.
Running the new literal-example method against the original `main` assets
failed as expected at **2:13 word 11**: the renderer selected `[की तरह]` instead
of the reviewed believing predicate. Surefire recorded one assertion failure
and zero setup errors. The same method passed on the corrected assets. The
negative-control run stops at its first failed expectation; it is not a count of
all old incorrect targets.

## Sources and review limits

The complete reading compared the repository's canonical **Tanzil Uthmani 1.1**
Arabic with its own existing **Aaris easy Hindi**, selected word fragments and
notes. Targeted grammar checks used the primary Quranic Arabic Corpus entries
for [2:60:25](https://corpus.quran.com/wordmorphology.jsp?location=(2:60:25)),
[2:96:16](https://corpus.quran.com/wordmorphology.jsp?location=(2:96:16)) and
[2:100:2](https://corpus.quran.com/wordmorphology.jsp?location=(2:100:2)). This
pass does not claim a new complete comparison against a separate Hindi
translation.

This is a single-assistant review. It does not constitute independent human
scholarly review. The native tests exercise the production renderer, but no
physical-handset session was run. The measured full-scope widths are 360 and
510 pixels; the results do not claim every possible device, font setting or
gesture. The preserved Hindi uses idiomatic paraphrases, so the contextual note
can be necessary to explain an Arabic distinction condensed by the sentence.

## Evidence and reproduction

- [Reading receipts for every ayah](reading-log.json).
- [Complete correction records](corrections.json).
- [Every changed selection](changed-selections.json).
- [Verification results, input hashes and negative-control assertion](verification.json).
- [Compact validation output](validation-output.txt).
- [Native reader harness and dependency preparation](../native-reader/README.md).

From this exact audited checkout:

```bash
python3 tools/build_easy_hindi.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
python3 docs/easy-hindi-reviews/juz-01-focused-audit-2026-12-05/verify.py
```

The last command verifies recorded bytes, complete receipt coverage, and
preservation of the original sentences. Hashes do not independently establish
semantic correctness. Later intentional data changes will require their own
audit snapshot rather than changing these historical hashes.

Prepare the native harness using the instructions linked above, then run the
same eight methods used in the final run:

```bash
mvn -f "$AARIS_NATIVE_WORK/pom.xml" -B \
  -Daaris.repo="$AARIS_REPO" \
  '-Dtest=ReaderHitTest#reviewedJuzOneLiteralTargetsKeepCompleteContext+productionTapAndLinkedSpansForEveryJuzOneWord+productionTapAndLinkedSpansForEveryJuzOneWordAtNarrowWidth+finalGlyphOfFirstFatihaWordSelectsTheWordAndWhitespaceDoesNot+openingBismillahAndAyahBodyKeepTheirExactIdentities+sharedExactFragmentsKeepArabicMeaningNotesAndHindiReverseTarget+malformedSharedOwnersAreRejectedByProductionParser+arabicMemberNotesSurviveHindiSelectionAndKeepTheGroupNote' \
  test
```

To reproduce the negative control, prepare a separate checkout at the recorded
base commit, keep the new harness test source, point `aaris.repo` at that
checkout, and run only
`ReaderHitTest#reviewedJuzOneLiteralTargetsKeepCompleteContext`. The expected
result is the 2:13:11 assertion failure recorded in `verification.json`.
