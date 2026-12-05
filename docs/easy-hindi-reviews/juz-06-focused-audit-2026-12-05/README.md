# Para 6: Hindi meanings, word selection and native touch review

Reviewed on 2026-12-05 against merged `main` at
`95b67fef0f83d72e354d18587353e4b4fa6b6454`.
The final branch also integrates the subsequently merged Para 4 work at
`be03e5016c0f2157ac2596124aa7330d54e8510e`. Para 6's before-rows are identical
at both baselines; its reviewed after-rows are unchanged by that integration.

The scope is **Para/Juz 6 only: An-Nisa 4:148–176 and Al-Ma'idah 5:1–81**.
The complete range contains **110 ayahs and 2,503 numbered Arabic words**.
The four separate opening Bismillah words before 5:1 are also exercised by the
native reader tests.

## Result

Corrections affect **28 ayahs, 45 Arabic-word highlight targets, and 46 word
meaning/note records**. These categories overlap; they are not additive counts
of distinct errors. Every changed target has an independently authored literal
expectation, alongside neighboring controls, for **118 total selection cases**.
Six additional examples check exact base meanings and the notes actually shown.

Only **5:1** changes the main Hindi sentence: `बताया जाएगा` becomes
`पढ़कर सुनाया जाएगा`, explicitly retaining the recitation sense of **يُتْلَى**.
The corresponding clause, short meaning and explanatory note agree with that
reading. All teacher summaries are preserved. The other 109 main Hindi
sentences in this para, canonical Arabic, archived reference editions and
**all 6,126 out-of-scope ayahs** keep the content of the integrated main baseline,
including its Para 4 corrections.

The reader uses the existing geometry-based Hindi touch handler for this para.
The code change adds only 4:148–176 and 5:1–81 to the previously enabled ranges.
Edition metadata is 1.3.9 and preserves the earlier focused Para 4 and Para 3
audits. The integration retains all 32 native test methods from both branches.

### Reproduced touch-routing defect

At 510 px in **4:148**, touching **को** within **बात को** selected
`Q:4:148:W:7` (**ٱلْقَوْلِ / बात**) instead of
`Q:4:148:W:6` (**مِنَ / को** in this authored Hindi rendering).
The old route used the nearest text caret for this para. The existing geometry
handler resolves the actual displayed Hindi fragment.

Both the complete baseline traversal and a separate literal gesture test
reproduce the error. The corrected route passes both widths, including short
word taps, long holds, neighboring whitespace, collapsed/expanded paragraphs,
and the actual Arabic underline and Hindi painted letters.

### Representative content repairs

| Reference | Corrected behavior |
| --- | --- |
| 4:157:3,13 | Include the existing shared subjects **हमने** and **उन्होंने** with their respective verbs, while keeping both denials separate. |
| 4:161:3–4 | Select the full passive **उन्हें रोका जा चुका था** for **نُهُوا**. The passive **जा** no longer belongs to **وَقَدْ**; its note explains prior completion separately. |
| 4:164:3; 4:174:4 | Complete **हाल हम … सुना चुके हैं** and **तुम्हारे पास … आ गया है**. |
| 4:168:11; 4:175:12; 5:16:1 | Include **रास्ता/रास्ते** in the Hindi compound for guidance, retaining the separate noun's selection and excluding its unrelated modifiers. |
| 4:173:15 | Complete **तो उन्हें वह … अज़ाब … देगा**, without absorbing the adjective **दर्द देने वाला**. |
| 5:1:12 | Show the recitation meaning **पढ़कर सुनाया जाएगा** in the sentence, short meaning and note. |
| 5:4:13,22 | Explain the animal-training participle and complete the expressions **शिकार के लिए सधाया हो** and **और … नाम … लो**. |
| 5:6; 5:7; 5:12 | Restore shared possessives, prepositions and subjects; complete **और … कर्ज़ … दोगे**. |
| 5:18:4 | Replace the generic note about divine plural speech with the actual speakers of the quoted **हम** claim. |
| 5:24:7–9 | **मَّا دَامُوا** selects **जब तक वे … हैं**; the locative **فِيهَا** retains **वहाँ**. |
| 5:46:2–3 | **عَلَى** selects **पर**, while **آثَارِهِم** selects **उनके पीछे उसी राह** and has the lexical base **उनके नक़्शे-क़दम**. |
| 5:48:45 | Include the shared **को** from **सबको** in **तुम … को … लौटना है**. The primary reverse-tap owner of **सबको** remains unchanged. |
| 5:53:6 | **أَقْسَمُوا** now highlights and explains **कसमें खाते थे**, rather than only **खाते थे**. |
| 5:54:15 | Share the single **होंगे** with **वे … नरम**, preserving **मज़बूत** as the other adjective. |
| 5:69:10; 5:81:4–5 | Include the shared **पर** with the relevant objects of belief. |
| 5:73:13–14 | Include the single written **इबादत के लायक** with the second Arabic deity-noun phrase, preserving the accepted main reading. |

The [complete correction record](corrections.json) shows every changed word,
before/after selections, short meanings and notes. Discontinuous fragments are
listed in reading order; their concatenation is not a replacement sentence.
Shared Hindi fragments keep one deterministic primary owner for reverse taps.

## Review and sources

Two AI reviewers read the complete assigned segments: 4:148–176 plus 5:1–20
(49 ayahs / 1,187 words), and 5:21–81 (61 ayahs / 1,316 words). Each read the
Arabic, main Hindi, summaries, every word's meaning, distinct notes and Hindi
ownership. Both compared their range with the stored Saheeh and Jalandhari
editions. The integrator read all 110 main passages against Saheeh and checked
all 28 corrected passages against the stored Hindi Omari edition.

Every proposed changed row was reviewed by the other segment reviewer. That
review narrowed 4:168's shared selection from **कोई रास्ता** to **रास्ता**;
**कोई** remains with the path noun. The integrator's additional 5:46 repair
also received an independent review. No unresolved content issue remained in
the proposals. [Cross-review record](cross-review.json).

Primary archived inputs, preserved unchanged:

- `source-vault/tanzil/quran-uthmani.txt` — canonical Tanzil Uthmani Arabic.
- `source-vault/translations/english_saheeh.json`.
- `source-vault/translations/urdu_jalandhari.json`.
- `source-vault/translations/hindi_omari.json` — additional changed-passage checks.

Targeted primary online checks include Quranic Arabic Corpus
[4:161:4](https://corpus.quran.com/wordmorphology.jsp?location=(4:161:4)),
[4:164:3](https://corpus.quran.com/wordmorphology.jsp?location=(4:164:3)),
[5:1:12](https://corpus.quran.com/wordmorphology.jsp?location=(5:1:12)),
[5:4:13](https://corpus.quran.com/wordmorphology.jsp?location=(5:4:13)),
[5:18:4](https://corpus.quran.com/wordmorphology.jsp?location=(5:18:4)),
[5:24:8](https://corpus.quran.com/wordmorphology.jsp?location=(5:24:8)),
[5:46:3](https://corpus.quran.com/wordmorphology.jsp?location=(5:46:3)), and
[5:53:6](https://corpus.quran.com/wordmorphology.jsp?location=(5:53:6)).
The existing interpretations at 4:155, 4:157, 4:159, 4:176, 5:6, 5:20,
5:29, 5:60 and 5:73 are retained; a difference between established reference
renderings was not automatically treated as an error.

## Verification

The native run uses production reader Java, the final packaged assets and
bundled AmiriQuran font under Robolectric 4.16.1, Android API 35, native graphics
and actual `MotionEvent` touches. Arabic text is 48sp.

| Check | Coverage |
| --- | --- |
| Complete traversal at 360 px | 110 ayahs; 2,503 body + 4 opening Arabic targets; 5,435 linked Hindi tokens |
| Complete traversal at 510 px | The same complete scope |
| Independent Hindi-letter expectations | 118, including all 45 changed selections and retained controls |
| Independent base/context/note cases | 6 |
| Short Hindi word regression | Tap, hold, whitespace and collapsed/expanded layouts at both widths |
| Integration regression | Retained Para 4 Hindi boundary tap/hold case rerun with the merged handler |
| Hindi build and structural validation | Complete pack; no missing ayahs or pending clauses |
| Existing validation regression suite | 51 tests |
| Scope protection | 6,126 outside ayahs and 357 other protected files unchanged |

The final native suite passed **5 methods, with 0 failures, errors or skipped
tests**. Its runtime inputs and executed test source were unchanged during the
run; the audit verifier checks all 170 recorded final input hashes against this tree.
The original four-method run and its 169 input hashes are preserved separately
in `verification.json` as `preIntegrationNative`.

The additional whole-project `tools/check.py` run passed the content identity
checks, including all 31,180 archived translation texts and footnotes, then
stopped at Java compilation because this host's OpenJDK 21 installation lacks
`lib/ct.sym` and cannot compile with `--release 17`. No compiler gate was relaxed.
This is separate from the successful native reader and 51 validator tests.
The repository's standard GitHub workflow uses a full Temurin 17 JDK.

Final method-level outcomes and input hashes are recorded in
[verification.json](verification.json). The traversal compares exact word
identities, painted Hindi selections, displayed meanings and contextual notes.
The separate static expectations establish the intended literal selections
without deriving expected text from the mapping arrays under test.

The semantic negative control runs the final corrected Java and new literal
test against the pinned baseline assets. It fails at **4:157:3**: the old data
selects only **मार डाला**, omitting **हमने**. The routing negative control fails
at **4:148:6**, selecting word 7 instead. Neither is a setup error; each run
stops at its first failed assertion and does not count all baseline defects.

### Reproduce

```bash
python3 tools/build_easy_hindi.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
python3 docs/easy-hindi-reviews/juz-06-focused-audit-2026-12-05/verify.py
```

Prepare a fresh temporary harness using the
[native-reader instructions](../native-reader/README.md), then run:

```bash
mvn -f "$AARIS_NATIVE_WORK/pom.xml" -B \
  -Daaris.repo="$AARIS_REPO" \
  '-Dtest=ReaderHitTest#productionTapsForEveryJuzSixWord+juzSixShortHindiWordTapAndHoldKeepExactTargets+reviewedJuzSixLiteralTargetsKeepCompleteContext+juzSixReviewedBaseMeaningsAndNotesStayVisible+juzFourHindiBoundaryTapsAndHoldKeepExactTargets' \
  test
```

The audit verifier checks literal character selections, complete Arabic word
coverage, source/runtime/export agreement, exact final row receipts, manifest
hashes and out-of-scope preservation. It compares against the pinned integration
baseline and proves Para 6's baseline rows agree with the initial review, without
fetching or rewriting files. [Integration review](integration-review.json),
[reading coverage](reading-log.json),
[literal cases](literal-cases.json), and [base/note cases](note-cases.json)
are included beside it.

These are AI source reviews and native software tests, not human scholarly
certification or a physical-phone session. Evidence covers the stated widths,
font, text size and gestures; hashes identify reviewed bytes and do not prove
semantic correctness.
