# Native reader verification

This harness exercises the production Android reader classes and the repository's
actual packaged Hindi assets. It uses Robolectric's native text/graphics engine,
API 35, real `MotionEvent` taps and the bundled `AmiriQuran.ttf` font. The complete
traversals cover the ranges below. Some ayahs appear in two traversals.

| Juz | Ayahs | Ayah count | Body words | Opening words | Reader width |
| --- | --- | ---: | ---: | ---: | --- |
| 1 (focused audit) | 1:1–2:141 | 148 | 2,522 | 4 | 360 and 510 px |
| 3 (focused audit) | 2:253–3:92 | 126 | 2,622 | 4 | 360 and 510 px |
| 4 (focused audit) | 3:93–4:23 | 131 | 2,506 | 4 | 360 and 510 px |
| 5 (focused audit) | 4:24–4:147 | 124 | 2,579 | 0 | 360 and 510 px |
| 6 (focused audit) | 4:148–5:81 | 110 | 2,503 | 4 | 360 and 510 px |
| 7 (focused audit) | 5:82–6:110 | 149 | 2,774 | 4 | 360 and 510 px |
| 8 (focused audit) | 6:111–7:87 | 142 | 2,566 | 4 | 360 and 510 px |
| 9 (focused audit) | 7:88–8:40 | 159 | 2,487 | 4 | 360 and 510 px |
| 10 (focused audit) | 8:41–9:92 | 127 | 2,389 | 0 | 360 and 510 px |
| 1–10 | 1:1–9:92 | 1,327 | 25,527 | 28 | 510 px |
| 10–20 | 8:41–29:45 | 2,185 | 28,532 | 80 | 510 px |
| 20–30 | 27:56–114:6 | 3,022 | 28,317 | 348 | 360 and 510 px |

Para 10 covers 5,347 Hindi tap targets at each width. The earlier route selected
a neighboring Arabic word when tapping **कि** in 8:41 at 360 px. Separate
literal expectations check examples including **हर मौके पर** (8:56) and
**पहली बार** (9:83). No opening Bismillah is added before 9:1.

Para 9 includes the four opening words before 8:1. At each width the focused
test also taps 5,486 Hindi words. At 360 px the previous reader selected a
neighbor when touching **के** in 7:88. The independent phrase tests include
the two verbs in 8:35 and the individual words for **मुमकिन** and **हमारे लिए**
in 7:89. To repeat the Para 9 checks and the Para 8 regression, run the
prepared harness with this Maven test selection.

```text
-Dtest=ReaderHitTest#productionTapsForEveryJuzNineWord+juzNineSelectsPreciseHindiPhrases+productionTapsForEveryJuzEightWord+juzEightSelectsPreciseHindiPhrases+juzFiveRoutingKeepsNeighboringRangesUnchanged
```

## What was checked

The [focused Para 6 audit](../juz-06-focused-audit-2026-12-05/README.md)
checks every Arabic word and 5,435 linked Hindi tokens at both widths. Its
four-method run includes 118 independent literal selections, six exact base/note
examples, and the 4:148 short **को** touch/hold regression with painted Arabic
underlines, neighboring whitespace and collapsed/expanded layouts. The original
route selects **बात** instead; the original content independently fails the new
4:157 shared-subject expectation. Final method results and input hashes are in
the focused report's `verification.json`. After integrating the Para 4 changes,
the final five-method run also repeats its Hindi boundary tap/hold regression.

The [focused Para 5 audit](../juz-05-focused-audit-2026-12-05/README.md)
checks every Arabic word and 5,393 linked Hindi tokens at both widths. Its
five-method run adds 113 independent literal selections, 71 visible meaning/note
cases, neighboring-range routing controls, and the adjacent **जिससे** tap/hold
regression in collapsed and expanded layouts. The original route fails at
4:24; original semantic assets fail at 4:29. Final inputs pass both expectations.

The [focused Para 4 audit](../juz-04-focused-audit-2026-12-05/README.md)
checks every Arabic word and 5,530 linked Hindi targets at both widths, 85
independent literal selections, 11 word-base/context examples, and the 3:101
boundary tap/hold regression. It covers collapsed/expanded layouts, whitespace,
and the separate member meanings inside the 4:23 auxiliary/verb phrase group.
Original routing selects word 11 instead of 13; original data fails the new
3:97 pilgrimage/house expectation. Final verification records exact inputs.

After Para 4 was merged into `main` during the Para 5 review, a fresh integration
run checked both complete scopes at both widths. All **10 methods** passed,
including 198 independent literal selections, 82 word/base/context examples,
both focused tap/hold regressions, the combined routing boundaries, and the
retained 3:13 adjacent-part regression. The merged route preserves Para 4 and
extends through 4:147 in that historical run; the subsequent Para 6 integration
extends this routing through 5:81. The
[Para 5 verification record](../juz-05-focused-audit-2026-12-05/verification.json)
keeps the original audit evidence and records the integration inputs separately.

The [focused Para 3 audit](../juz-03-focused-audit-2026-12-05/README.md)
checks every Arabic word and 5,719 linked Hindi tokens at both widths. Its
four-method run adds 66 independent literal selections, five word-base examples,
and the adjacent Hindi `इसमें` touch/hold regression in collapsed and expanded
layouts. The original route and original semantic data each fail their relevant
negative control; final inputs pass.

The full traversal taps each rendered Arabic word, verifies its exact word ID,
compares the actual painted Hindi selection with the decoded owners, checks the
inline phrase meaning, and verifies that the correct contextual note remains
visible. It also checks individual member meanings inside phrase groups. This
traversal establishes runtime/data consistency; the separate audit reports
record their semantic reviews and the sources used for each pass.

The 160 literal phrase cases (86 retained earlier cases and 74 added for Juz 10–20) provide an independent check for reviewed repairs.
Their expected Hindi strings were written after reading Arabic and Jalandhry,
not generated from link arrays or glosses. They compare exact letter/mark/digit
positions in the rendered Hindi text, using unique anchors for repeated words.
Whitespace and punctuation are excluded from this character comparison. Cases
include multiword verbs, shared prepositions and pronouns, negative exceptions,
nominalized clauses, and the preserved original Hindi sentences.

The Juz 20–30 traversal uses the packaged Android assets at two widths. It
checks all 51 restored notes for individual Arabic words within shared phrases.
Another 35 literal cases check the Hindi selection against the reviewed text,
including complete predicates, shared Hindi words such as जिसके and corrections
to the passage at 98:1.

The focused Juz 1 run adds a complete 148-ayah traversal at both 360 and 510
pixels and 89 literal examples. These expectations come from reading the Arabic
and existing Aaris Hindi, including contextual notes, and cover every changed
selection in that pass. The new literal method fails on the pre-fix assets at
2:13 word 11 and passes on the corrected assets. Its eight-method run and
reproduction command are recorded in the
[focused Juz 1 report](../juz-01-focused-audit-2026-12-05/README.md).

Six focused test methods cover:

- The final glyph of an RTL word and adjacent unowned whitespace.
- Separate identities for opening Bismillah and numbered ayah words.
- Shared Hindi fragments with the tapped Arabic member's note and deterministic
  primary ownership for reverse Hindi selection.
- Rejection of malformed shared-owner arrays by the production Java parser.
- Individual member notes alongside valid group notes, exact-note deduplication,
  and switching from Hindi selection back to the same Arabic member.

Six independent contextual examples also check master/burden/there meanings and
original notes after group splits.

The test uses a 510-pixel reader width and 48sp Arabic text for the complete
traversal; the isolated glyph/opening identity tests also use 1100 pixels. These
results do not claim every device/font/size combination or every user gesture.

## Reproduce

Use a Linux environment with Python 3, JDK 17 and Maven. The audited run used
Temurin 17.0.17+10 and Maven 3.9.12. `pom.xml` pins JUnit 4.13.2,
Robolectric 4.16.1, Android-all `15-robolectric-12650502`, AndroidX Test Monitor
1.8.0, Espresso Idling Resource 3.7.0 and Surefire 3.5.4. The two AndroidX AAR
archive hashes are checked by `prepare.py`; their `classes.jar` files are used
as local system dependencies. Dependency binaries are not stored in this folder.

From the repository root, after generating the current runtime assets:

```bash
python3 tools/build_easy_hindi.py
export AARIS_REPO="$(pwd)"
export AARIS_NATIVE_WORK="$(mktemp -d)"
python3 docs/easy-hindi-reviews/native-reader/prepare.py \
  --repo "$AARIS_REPO" --workdir "$AARIS_NATIVE_WORK"
mvn -f "$AARIS_NATIVE_WORK/pom.xml" -B \
  -Daaris.repo="$AARIS_REPO" -Dtest=ReaderHitTest test
```

Set `JAVA_HOME` to your JDK 17 installation if needed. The explicit `aaris.repo`
property is required; the Java test has no machine-specific default path. The
setup copies the current production Java into the temporary test directory and
records its hashes. Run preparation again after changing production Java.
Runtime Hindi assets, Arabic text and the font are read from `aaris.repo`.

For an existing trusted cache, pass `--monitor-aar /path/monitor.aar` and
`--idling-aar /path/idling.aar` to `prepare.py`; their hashes are still checked.
Otherwise the helper downloads the pinned archives from Google's Android Maven
repository. Maven resolves its other dependencies from Maven Central.

The audited environment used its standard HTTPS proxy and trusted Java CA store.
If your environment requires a proxy, configure Maven's proxy settings and the
JVM `http.proxyHost` / `http.proxyPort` / `https.proxyHost` /
`https.proxyPort` properties for Robolectric's dependency loader. Keep TLS
certificate verification enabled. No particular proxy address or host-specific
certificate path is required by this harness.

Surefire writes method-level results to
`target/surefire-reports/TEST-com.aaris.quran.ReaderHitTest.xml` and the adjacent
text report. A successful run prints the 86 and 74 literal cases, six note/base cases and all scope counts.
Robolectric may mention that API 36 requires Java 21; this harness explicitly
selects API 35 and does not request API 36.

## Recorded run

`verification.json` preserves the earlier Juz 1–10 run and its original hashes.
The ten-method Juz 10–20 run is recorded separately in
[`../juz-10-20-tap-audit-2026-12-05/native-verification.json`](../juz-10-20-tap-audit-2026-12-05/native-verification.json).
It checks the production Java against preparation hashes, verifies the executed
test source copy, records the final runtime/source hashes, and states the exact
limits of the evidence. Runtime inputs were not edited during that final run.
The accompanying audit report and reading receipts record the source comparison.

The focused Juz 1 eight-method run is recorded in
[`../juz-01-focused-audit-2026-12-05/verification.json`](../juz-01-focused-audit-2026-12-05/verification.json),
including the 89 literal expectations, both full-scope widths, exact input
hashes, and the original-data negative control. Historical records above are
preserved rather than overwritten.

## Para 5/6 integration (edition 1.3.10)

Both original audit reports and their pinned verification receipts are retained as historical snapshots. The merged runtime enables the reviewed route across all of An-Nisa and through Al-Maida 5:81; the native test boundary at 5:82 still checks that the next para remains on its previous route. Para 5 and Para 6 traversal and contextual assertions are kept together. The original per-para verification scripts compare against their historical baselines and must be run at their recorded audit commits, not at this later combined edition. No new native test result is claimed by the integration itself.
