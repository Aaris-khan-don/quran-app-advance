# Native reader verification

This harness exercises the production Android reader classes and the repository's
actual packaged Hindi assets. It uses Robolectric's native text/graphics engine,
API 35, real `MotionEvent` taps and the bundled `AmiriQuran.ttf` font. The complete
scope is 1:1 through 9:92: 1,327 ayahs, 25,527 Arabic body words and 28 prefatory
Bismillah words. It is a repeatable native Android test, not a physical-device
manual-tap claim.

## What was checked

The full traversal taps each rendered Arabic word, verifies its exact word ID,
compares the actual painted Hindi selection with the decoded owners, checks the
inline phrase meaning, and verifies that the correct contextual note remains
visible. It also checks individual member meanings inside phrase groups. This
traversal establishes runtime/data consistency; semantic correctness comes from
the separate Arabic/Jalandhry reviews.

The 86 literal phrase cases provide an independent check for reviewed repairs.
Their expected Hindi strings were written after reading Arabic and Jalandhry,
not generated from link arrays or glosses. They compare exact letter/mark/digit
positions in the rendered Hindi text, using unique anchors for repeated words.
Whitespace and punctuation are excluded from this character comparison. Cases
include multiword verbs, shared prepositions and pronouns, negative exceptions,
nominalized clauses, and the preserved original Hindi sentences.

Five additional focused test methods cover:

- The final glyph of an RTL word and adjacent unowned whitespace.
- Separate identities for opening Bismillah and numbered ayah words.
- Shared Hindi fragments with the tapped Arabic member's note and deterministic
  primary ownership for reverse Hindi selection.
- Rejection of malformed shared-owner arrays by the production Java parser.
- Individual member notes alongside valid group notes, exact-note deduplication,
  and switching from Hindi selection back to the same Arabic member.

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

### Juz 11–20

The default invocation above still traverses Juz 1–10. To traverse the second
batch, pass `-Daaris.scope=11-20`. This selects exactly 9:93–29:45: 2,058 ayahs,
26,143 Arabic body words and 80 prefatory Bismillah words. The original 86
literal checks and focused reader checks remain enabled. A separate fixture file
contains the independently reviewed second-batch literal phrase expectations:

```bash
mvn -f "$AARIS_NATIVE_WORK/pom.xml" -B \
  -Daaris.repo="$AARIS_REPO" -Daaris.scope=11-20 \
  -Daaris.phraseFixtures="$AARIS_REPO/docs/easy-hindi-reviews/juz-11-20-tap-audit-2026-12-05/tap-review/phrase-oracles.json" \
  -Daaris.noteFixtures="$AARIS_REPO/docs/easy-hindi-reviews/juz-11-20-tap-audit-2026-12-05/tap-review/preserved-note-oracles.json" \
  -Dtest=ReaderHitTest test
```

The second-batch fixture test is skipped in the default 1–10 invocation. During
a second-batch run its fixture file is required; missing or empty expectations
fail the test. The complete traversal verifies runtime consistency and note
visibility; it does not establish semantic correctness by itself.

An independently authored phrase case may additionally specify `glossEquals`.
After the production Arabic tap, the same test checks that the meaning panel is
visible and that the Hindi text after its Arabic/Hindi separator exactly matches
that literal expectation. It reads the actual `TextView`, so a standalone
`wordMeanings.contextMeaning` entry cannot conceal an incorrect displayed link
gloss. For retained groups, the expected popup is the genuine combined phrase;
individual member explanations can additionally use `noteContains`. These
expectations are reviewed literals, not copied from generated runtime data.

The separate `originalContextNotesRemainVisibleOnEveryCoveredTap` test requires
the note fixture during a second-batch run. It performs a production Arabic tap
for every original non-generic note obligation and checks that the note is
visible immediately and still contains its reviewed text. A note originally
covering several Arabic positions creates an obligation at each position. This
guards against a group split preserving a useful note on only one of its former
members. Default generated gloss descriptions are excluded because corrected
meanings legitimately change those descriptions. Verified wrong source notes
are listed explicitly in the fixture's exceptions, together with their
replacement requirements. This preservation gate makes no semantic coverage or
independent highlight-range claim.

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
text report. A successful run prints the 86 literal cases and all scope counts.
Robolectric may mention that API 36 requires Java 21; this harness explicitly
selects API 35 and does not request API 36.

## Recorded run

`verification.json` records the final method results, exact tested file hashes,
scope counts and dependency/archive hashes. The app Java, source data and runtime
assets are compared again after the run so the receipt cannot silently refer to
files changed while the tests were running. The root audit report separately
records semantic reviews and source decisions.
