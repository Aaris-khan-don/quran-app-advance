# Para 5 native regression design

**This file documents test design and fixture coverage, not an execution result.**
The final execution receipts are [native-focused-run.json](native-focused-run.json) and
[native-full-run.json](native-full-run.json). `native-prefinal-run.json` records an earlier candidate
and is retained separately as historical evidence.
The full-suite execution history is preserved in
[native-full-initial-attempt.json](native-full-initial-attempt.json) and
[native-full-recovery.json](native-full-recovery.json). The initial attempt lost
one test JVM with exit 137 and no method XML; its 37 unreported methods were
repeated in five smaller sequential batches. The final receipt combines the 80
completed initial outcomes with those 37 successful retry outcomes, with no
duplicate or missing methods. The cause of the process termination was not
established; no test or functional input changed for recovery.

The reviewed scope is An-Nisa 4:24–4:147: 124 ayahs and 2,579 Arabic body words.
The fixtures below are editorial expectations for the recovered report findings;
they are separate from the production Hindi owner arrays. The existing complete
traversal checks every linked Hindi word or subword at 360 and 510 pixels and
now repeats the same set in expanded-clause layout. Arabic taps preserve the
exact canonical word identity, visible Hindi selection, popup and note. All
219 Arabic members of multiword groups must have explicit nonempty individual
base, context and teaching-note fields. Every Para 5 Arabic tap checks that the
individual meaning is visible while the reviewed phrase selection is retained.

## Independent fixtures

| File | Cases | Purpose |
| --- | ---: | --- |
| `literal-cases.json` | 75 | Exact Hindi characters selected by the reviewed Arabic word, including both members of the 4:58 action and exclusion of added conjunctions. |
| `reverse-cases.json` | 52 | Exact Arabic primary owner for fresh Hindi taps and long presses at both widths and layouts. |
| `neutral-cases.json` | 8 | Added Hindi `और` cannot create a callback, change selection, add highlight or pin a word; the neighboring Arabic card excludes that connector. |
| `base-cases.json` | 81 | Pronoun-bearing prepositions, particles, passive morphology, verbal nouns, plural demonstratives and future markers. |
| `note-cases.json` | 15 | Literal/context differences are explained in the visible card, including the meaning of hijrah. |

The 4:58 expectations are explicit: `तो` belongs to word 9 `وَإِذَا`; the
second `फैसला करो` belongs primarily to word 14 `تَحْكُمُوا۟` and is also
selected by word 13 `أَن`. Independent forward and reverse assertions protect
both the shared relation and the primary target.

## Focused methods

```text
ReaderHitTest#paraFiveFinalLiteralSelectionsStayExactAtBothWidths+paraFiveFinalIndependentReverseTargetsAtBothWidths+paraFiveFinalLexicalBasesStayVisibleAtBothWidths+paraFiveFinalContextNotesExplainMorphologyAndPronouns+paraFiveConditionalParticleKeepsIndependentReverseOwnerAndSharedVerb+paraFiveInsertedConjunctionsRemainNeutral+paraFiveHijrahWordingKeepsItsOwnArabicVerbs+paraFiveAdditiveParticleKeepsItsOwnArabicConjunction
```

Keep the existing five Para 5 methods in the final focused run, including the
complete traversal, adjacent `जिससे` tap/hold regression, retained literal and
meaning fixtures, and neighboring-range routing controls. The final retained
suite must run after all content and fixtures are settled.

## Baseline negative controls

The five methods below were exercised against the baseline runtime asset from
`819caac41a7699a1491c2bf80323c45bbbab43cc`. The receipts preserve the executed
harness and independent fixture snapshots, which predate later additions to
the final regression suite:

- `paraFiveConditionalParticleKeepsIndependentReverseOwnerAndSharedVerb`
- `paraFiveInsertedConjunctionsRemainNeutral`
- `paraFiveFinalLexicalBasesStayVisibleAtBothWidths`
- `paraFiveHijrahWordingKeepsItsOwnArabicVerbs`
- `paraFiveAdditiveParticleKeepsItsOwnArabicConjunction`

Each reproduced its original defect, with no setup errors. The historical
seven-method positive run is preserved in `negative-control.json`; the extra
4:45 additive-particle baseline failure and its final positive result are in
`additional-negative-control.json`. All five original expectations remain in
the final focused run. Baseline and fixed snapshots isolate these canaries
from concurrent content edits. The receipts record executed input hashes and
method-level Surefire results. A source-data comparison alone is not a native
gesture result.

## Environment and limits

Use the repository's `native-reader/prepare.py` and pinned POM dependencies with
JDK 17 or newer and Maven. Current preparation uses Java 21.0.13.1 and Maven
3.9.12; the JDK compiler module is available despite the missing `javac` launcher.
The two AndroidX archive hashes remain verified by the preparation helper.
Standard proxy settings may be needed by Maven and Robolectric's Java resolver;
TLS verification remains enabled.

These checks exercise real Android text layout and MotionEvent paths through
Robolectric's native graphics engine, API 35 and the bundled font. They do not
constitute an installed APK test on the user's physical phone. Language reading
passes and scholarly review are separate from the automated checks.
