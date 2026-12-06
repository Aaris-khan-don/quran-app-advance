# Juz 27–28: continued Arabic/Hindi and native reader review

Review date: **2026-12-06**. This completes the interrupted work in
[PR 115](https://github.com/sundamunda299-rok/quran-app-advance/pull/115), using
the actual saved source, per-ayah readings, independent fixtures and input
hashes. The final comparison baseline is merged main
`f49386ad019a487387e4cddd29b719ac575ecdcf`, including the accepted Juz 25–26 work.

This directory records the reviewed inputs. **Exact pre-merge and post-merge
execution results belong to the commit-bound GitHub checks and the final
verification section of PR 115.** Historical receipts below retain their own
original scope and dates; they do not stand in for the final combined run.

## Canonical scope

The starts come from the app's
[`QuranData.Juz`](../../../source-vault/tanzil/quran-data.js) table. The end of
each para is the last streamed canonical row before the next start in
[`quran-uthmani.txt`](../../../source-vault/tanzil/quran-uthmani.txt).

| Juz | First ayah | Last ayah | Next start | Ayahs | Arabic body words | Opening words |
| --- | --- | --- | --- | ---: | ---: | ---: |
| 27 | 51:31 | 57:29 | 58:1 | 399 | 2,528 | 24 |
| 28 | 58:1 | 66:12 | 67:1 | 137 | 2,618 | 36 |
| Total | 51:31 | 66:12 | — | **536** | **5,146** | **60** |

Juz 27 includes 51:31–60 and Surahs 52–57. Juz 28 includes Surahs 58–66.
The fifteen unnumbered opening Bismillahs belong to Surahs 52–66 and keep
separate `:B:` word identities. No opening is inserted at 51:31.

## Where the interrupted work resumed

The recovered staged tree was **exactly** the published PR 115 head
`24a4e91ffd8b066b89b2d0d5870e8a35e9d3bb1b`, tree
`e5916433bdea0a5445b84ab6d87072b156e0ae8c`. Its earlier
[PR workflow](https://github.com/sundamunda299-rok/quran-app-advance/actions/runs/47598486805)
had passed, but that head preceded the merged Juz 25–26 work. Its 72-method
native receipt could not replace the later main branch's 81-method suite.

The [recovery provenance](resume-reuse.json) preserves the six primary
per-ayah ledgers and their source hashes. Together they cover every one of the
536 ayahs, with individual linguistic conclusions. **494 final recovered rows
were byte-equivalent after canonical JSON serialization to those reviewed
snapshots.** The other **42 rows** were explicitly identified and read again:

| Continued reading | Ayahs | Evidence |
| --- | ---: | --- |
| Seven later changes in Juz 27 | 7 / 29 body words | [Per-word reading](resume-j27-other.json), [independent cross-review](cross-review-j27.json) |
| Every revised Surah 55 refrain, with its local context | 31 / 124 body words | [Thirty-one separate readings](resume-j27-refrains.json) |
| Later changes at 58:3, 59:6, 65:4 and 66:10 | 4 / 101 body words | [Full reading](resume-j28.json), [independent cross-review](cross-review-j28.json) |

Reading and processing used bounded surah/ayah batches. Repeated refrain
occurrences were read separately; a deduplicated word list was not treated as
proof of complete review. The primary ledgers cover all 536 ayahs; the older
named secondary receipts cover 294 Juz 27 and 99 Juz 28 ayahs, so they are not
described as a second full reading of every ayah.

The [final scope snapshot](final-scope.json) links every ayah to its inherited
review or completed resumed receipt and verifies all final row hashes. The
22 original review files remain byte-identical under [inherited](inherited/).
Their historical comparison baselines and execution claims remain historical.

## Actual changes against merged main

| Scope | Source ayahs improved | Full Hindi paragraphs changed | Phrase groups before → after | Meaningful unlinked fragments before → after |
| --- | ---: | ---: | ---: | ---: |
| Juz 27 | **330** | **122** | 88 → 0 | 44 → 0 |
| Juz 28 | **137** | **80** | 109 → 0 | 47 → 0 |
| Total | **467** | **202** | **197 → 0** | **91 → 0** |

A source-row change can be a translation, word meaning, note or owner change.
A paragraph change is an exact `fullAyahEasy` difference, including a wording
or spacing correction; the counts are not a count of theological errors.
All 5,146 Arabic body words now have their own singleton learning link.
Genuine shared Hindi grammar remains explicitly shared, with its primary
reverse owner and explanation; it is not forced into false one-to-one grammar.

All **97 authored source files outside Surahs 51–66** are byte-identical to
main. Within Surah 51, **51:1–30** is identical both as parsed data and raw ayah
JSON bytes; its generated rows also remain unchanged. Canonical Arabic,
attributed translation archives, accepted Fatiha data and prior review evidence
are preserved. The edition is **1.3.21** and retains the complete 25–26 audit
metadata under `priorFocusedJuzTwentyFiveTwentySixAudit`.

## Examples and editorial decisions

- **52:3:** The writing surface is now the clear Hindi **चमड़े के पन्ने**.
  The popup preserves *raqq* and distinguishes it from the separate adjective
  **खुले हुए** and relation **पर**.
- **52:29:** *Kahin* is explained as someone claiming hidden reports through
  jinn. The previous broad explanation could wrongly suggest a denial of all
  information about unseen matters. The reminder command, divine favor and
  both negated accusations are preserved.
- **Surah 55:** All 31 refrains explicitly address **तुम दोनों**. W1 owns
  **तो / किन-किन / को**, W2 **नेमतों**, W3 **अपने रब की**, and W4
  **तुम दोनों / झुठलाओगे**. The dual possessive suffix legitimately shares
  **तुम दोनों** with W3; a Hindi tap selects W4 as the primary subject owner.
- **56:2 and 56:81:** Supported alternative interpretations are retained and
  disclosed in notes. **कोई झुठलाने वाला नहीं होगा** is distinguished from
  the literal falsehood sense; **हल्के में लेते हो** keeps a clear lexical
  base for **مُدْهِنُونَ** without an awkward Hindi gloss.
- **58:3:** Zihar is the declaration of marital prohibition, not any ordinary
  comparison with one's mother. **فَتَحْرِيرُ / رَقَبَةٍ** have separate
  freedom/neck-person meanings plus the full emancipation idiom explanation.
- **59:6:** **जिस** and **पर** select **مَن** and **عَلَىٰ** respectively.
  The negative coordination with camels is separated from a prohibitive sense.
- **65:4:** **माहवारी आने** belongs to the event noun **الْمَحِيض** and
  only **की** to **مِنَ**. **أَشْهُرٍ** has the base **महीने**, with the
  Hindi copula explained separately. The final clause has natural Hindi order
  and an explicitly explained divine subject. Both menstruation categories
  and the complete pregnancy/birth term are preserved.
- **66:10:** Faith-related betrayal is distinguished from an allegation of
  sexual infidelity. Both wives and their two husbands have clear pronoun
  referents. **ضَرَبَ مَثَلًا** retains each word's base and the whole
  example-giving idiom.

The individual receipts identify the references actually read: Tanzil Arabic,
archived Jalandhari Urdu, Al-Omari Hindi and Saheeh English, with targeted
original Arabic tafsir and Quranic Arabic Corpus checks. Relevant resumed
sources include [Tabari 58:3](https://quran.ksu.edu.sa/tafseer/tabary/sura58-aya3.html),
[Ibn Kathir 59:6](https://quran.ksu.edu.sa/tafseer/katheer/sura59-aya6.html),
[Tabari 65:4](https://quran.ksu.edu.sa/tafseer/tabary/sura65-aya4.html) and
[Ibn Kathir 66:10](https://quran.ksu.edu.sa/tafseer/katheer/sura66-aya10.html).

## Reader integration and regression protection

The production change extends the existing precise Hindi glyph touch handler
continuously through **66:12**. The recovered branch's older range had omitted
the newly accepted Juz 25–26 route; merging main preserves those fixes.
**67:1 and later retain their prior route.** Scope checks cover 51:30/51:31,
57:29/58:1 and 66:12/67:1 at both widths.

All **81 main native test methods remain**, with six new methods, for **87**.
Earlier complete traversals, exact visible-Hindi coverage, individual popup
checks and fresh selection callbacks remain strict. The only earlier oracle
changes separate **थे** from the following verb in 52:14 and 62:8 and update
the now-reviewed boundary probes. The accepted 43:72 and 46:16 auxiliary
corrections remain intact. [Independent technical review](technical-review.json).

## Final verification inputs and commands

| Independent fixture | Juz 27 | Juz 28 | Total |
| --- | ---: | ---: | ---: |
| Complete Arabic-to-Hindi selections | 850 | 934 | **1,784** |
| Primary Hindi-to-Arabic targets | 586 | 835 | **1,421** |
| Exact base/context/note expectations | 411 | 530 | **941** |

These fixture categories overlap and are not added together as distinct Quran
words. They are authored expectations, not answers generated from production
owner arrays. Native tests send fresh taps and holds at **360 and 510 px** in
collapsed and expanded Hindi. Complete traversals cover every body/opening
word and every meaningful Hindi target; separate tests cover all fifteen
openings. Tests use **Robolectric API 35 native text/graphics**, production
reader classes, actual packaged assets and the bundled Amiri Quran font.

The **73-test Python suite** includes all earlier 67 tests plus six new gates,
including source/runtime/export equality for every reviewed word's base,
context and teacher note. The builder includes all 6,236 ayahs; the authored
source structural validator covers 6,229, and `tools/check.py` verifies the
complete runtime pack including the seven accepted Fatiha ayahs. Local
execution details and input log hashes are recorded in
[verification.json](verification.json).

```sh
python3 tools/build_easy_hindi.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
AUDIT_READER_WORK=$(mktemp -d /tmp/aaris-juz27-28-reader.XXXXXX)
python3 docs/easy-hindi-reviews/native-reader/prepare.py --repo "$PWD" --workdir "$AUDIT_READER_WORK"
mvn -B --no-transfer-progress -f "$AUDIT_READER_WORK/pom.xml" -Daaris.repo="$PWD" -Dtest=ReaderHitTest test
```

The workflow runs the full native suite, offline evidence rebuild, Hindi/data,
core and Hadith checks, followed by separate Gradle invocations for **Debug
APK, Release APK, Lint and Release AAB**. No gate is disabled. Both PR and push
path filters include this audit directory. Merge requires successful checks
at the exact final PR head, followed by successful checks at the resulting
main commit; those immutable run links are recorded in
[PR 115](https://github.com/sundamunda299-rok/quran-app-advance/pull/115).
