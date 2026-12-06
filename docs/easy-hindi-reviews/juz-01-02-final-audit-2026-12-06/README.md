# Para 1–2 Hindi meanings, tap ownership and word details

Review date: **2026-12-06 (Asia/Kolkata)**. Baseline: `1873c6e479050d861a692c3087566d259e425178`.

This change resolves the findings recovered from the earlier Hindi tap audit, then reviews the complete first and second paras again. The scope is **Al-Fatiha 1:1–7 and Al-Baqarah 2:1–252: 259 ayahs, 819 reading clauses, 5,101 Arabic body-word positions and 6,030 Hindi segments**. The four prefatory Bismillah words before 2:1 are additional reader targets.

The authored corrections affect **140 Baqarah ayahs and 267 runtime word cards**, including five Al-Fatiha base-meaning corrections. Four full Hindi paragraphs and one teacher summary change. [The complete before/after ledger](changes.json) records every changed word card, paragraph and summary. No authored Baqarah row after 2:252 changes.

## Recovered findings and corrections

[The original checklist](prior-findings.json) contains all **159 concrete findings**: 143 word cards, ten Hindi primary targets, and six prohibition notes. It also retains the five Fatiha consistency findings, all 410 missing-Hindi coordinates and all 27 negation-bearing source phrases. Every originally reported bad word-card string has been replaced or given the reviewed contextual equivalent.

The additional sequential reads corrected incomplete lexical meanings, missing person/number/possessive information, source-relative particles presented as nouns, incomplete prohibition explanations, and generic grammar descriptions that did not explain the actual ayah. For example, 2:60's رِزْقِ now gives **रोज़ी / दी हुई रोज़ी**; 2:25's affirmative مِن no longer receives a negative-emphasis explanation. The nominalizing مَا notes explain the particular following action without assigning that verb's dictionary meaning to مَا itself.

The four paragraph refinements are:

| Ayah | Correction |
| --- | --- |
| 2:14 | The speakers' claim reads **हम तो बस उनका मज़ाक़ उड़ाते हैं**, matching the present nominal statement. |
| 2:83 | The Hindi preserves the direct **तुम** address and the following state of turning away. |
| 2:196 | **जब तुम लौट आओ** preserves the addressed plural in رَجَعْتُمْ. |
| 2:210 | **मामले का फ़ैसला कर दिया जाए** keeps الأمر as the matter and قُضِيَ as deciding it. |

The 2:236 summary now distinguishes **शारीरिक संबंध बनने** from **महर तय होने**. The final notes also explain the negative coordination of أَوْ in that ayah.

## Exact Hindi primary targets

The Hindi fragment's primary owner determines a reverse tap. Its reviewed shared owner continues to receive the same highlight when that Arabic word is selected.

| Ayah | Hindi fragment | Correct primary | Retained shared owner |
| --- | --- | --- | --- |
| 2:9 | ही | w7 إِلَّآ | w5 |
| 2:20 | कर सकता है | w25 قَدِيرٌ | w22 |
| 2:106 | कर सकता है | w19 قَدِيرٌ | w16 |
| 2:109 | कर सकता है | w33 قَدِيرٌ | w30 |
| 2:128 | दोनों | w3 مُسْلِمَيْنِ | w2 |
| 2:143 | बस | w19 إِلَّا | w13 |
| 2:148 | कर सकता है | w19 قَدِيرٌ | w16 |
| 2:177 | माल | w20 ٱلْمَالَ | w22 |
| 2:213 | ही | w23 إِلَّا | w20 |
| 2:235 | बात, in the proposal clause | w4 فِيمَا | w6 |
| 2:196 | रहते | w64 حَاضِرِى | w62 |
| 2:229 | देकर | w33 ٱفْتَدَتْ | w34 |

The last two corrections were found during this review. Native regression fixtures specify these owners independently of the production alignment arrays; later **भली बात** in 2:235 correctly keeps its separate w25 owner.

## Word details and Recall

A Hindi phrase selection now carries its complete selection into the detail sheet. All **144 multiword groups, containing 294 members**, retain every member identity. The sheet shows the group meaning and each member's own meaning; selecting a member opens its own detail, Recall and private-note actions. Selecting an Arabic word continues to select that exact word. The current selection is resolved when details opens, preventing a stale first-member callback.

Individual Hindi details and Recall use the authored **आसान हिंदी · Aaris** word meaning, base and contextual note. This fixes the 410 previously missing Hindi positions and prevents imported **[[MISSING]]** markers, a source phrase or the old 2:185 typo from becoming an individual Hindi card. Source labels distinguish the authored reading layer from imported Data Quran values. The selected Recall language is respected; opening Hindi details does not change the user's language preference.

Fatiha's explicit base values now survive export generation. All **29 words × three fields**—base, contextual meaning and teacher note—agree between runtime and export. The release validator enforces that parity.

## Source mapping and provenance

The content database is schema 2. A separate `source_gloss_span` table holds source phrases with their complete Arabic range and attribution. The archived source files remain unchanged.

- All 27 reviewed Hindi negative source phrases retain their negation on the complete phrase. For example, **नहीं पसंद करता** is attributed to **لَا يُحِبُّ**, not taught as the isolated meaning of يُحِبُّ. The individual verb uses its authored Hindi card.
- At 2:181, an explicit reviewed span maps source **بَعْدَ مَا** to canonical words 3–4. Every source span must match the entire canonical Arabic sequence. Word 5 سَمِعَهُۥ and the following ayah retain their correct identities.
- The joined 2:181 source phrase is available in Hindi, English and Urdu as a phrase. It is not copied into both individual-word gloss fields. The six displaced Urdu entries at canonical positions 5–10 are withheld; their original bytes remain archived. Correct authored Hindi and the independently aligned English values are available.
- Import treats publisher absence markers as null. Runtime guards reject absence markers independently as well.
- The published word-audio identity remains **77,326 words** and keeps its existing hash. The fourteen newly text-aligned 2:181 words remain outside that published audio identity, alongside the seven previously deferred words.

`tools/quran_source_gloss_review.json` contains the explicit reviewed decisions. The builder rejects an unrecognized review schema/source, duplicate alignments, noncontiguous spans, Arabic mismatches, out-of-range source words and unapplied review entries. Gradle declares this registry as a content-pack input, so registry-only corrections trigger a rebuild.

## Three complete reading passes

The review receipts distinguish actual sequential readings from automated checks and preserve the version and exact fields inspected.

| Scope | Passes and coverage |
| --- | --- |
| Para 1: 148 ayahs / 2,522 words | Three complete final reads on one unchanged scope: Arabic/reference comparison and contextual cards; all base/context cards and summaries; all Hindi owners and runtime clause/group/member notes. Earlier discovery passes do not count as these three. |
| Para 2: 111 ayahs / 2,579 words | Three complete final full-field sequential reads on one unchanged scope after all four last note refinements: two by the Para 2 reviewer and one independent read. Each includes every paragraph, summary, individual base/context/note, runtime clause/group note and exact Hindi primary/shared owner. Earlier focused/discovery reads are excluded from this final-three count. |

Receipts:

- [Para 1 readings](para-01-reading-receipt.json) and [87 Fatiha field comparisons](para-01-fatiha-consistency.json).
- [Para 2 review history and final three-read summary](para-02-reading-receipt.json), [two complete final reads](para-02-final-full-readings.json), and [independent complete final third read](para-02-final-independent-reading.json).
- [Independent peer review of all 146 changed Para 2 records, seven taps and changed prose](para-02-independent-peer-review.json).

The scoped hashes are independently reproduced by `verify.py`. Hash agreement identifies the reviewed content; it is not counted as another semantic reading. No unresolved content issue was identified after these passes and the independent changed-content review.

## Verification and reproducibility

The checked-in [native verification receipt](native-verification.json), [native result summary](native-results.txt), and [sanitized Surefire report](native-surefire.xml) record the exact executed methods, assertions, versions and inputs. The native suite uses production reader classes, the shipped assets, Android API 35 native text/graphics, widths 360 and 510 px, and collapsed/expanded layouts. It checks all 5,101 body-word meanings, all 144 groups, all 28 Hindi source phrase spans and 96 independent tap/hold cases for the twelve corrected targets, alongside the retained full Para 1–2 traversals and literal cases.

The complete retained **98-method ReaderHitTest suite also passed: 0 failures, 0 errors, 0 skipped, in 938.011 seconds**. This includes the broader Juz 1–10 traversal and the existing regressions across all 30 paras. No additional production or fixture edit was needed. All 172 executed class/harness/runtime/fixture inputs stayed unchanged. See the [full-suite receipt](native-full-suite-verification.json), [all method results and recorded traversal output](native-full-suite-results.txt), and [sanitized full-suite XML](native-full-suite-surefire.xml). This broader runtime check is separate from the new semantic rereads of paras 1 and 2.

Two isolated negative controls demonstrate that the new tests catch the original defects: baseline content selects w5 instead of w7 for **ही** at 2:9, and a first-member-only callback loses the second member of 2:22's group. Those controls never modify the working candidate.

The four intentionally changed paragraphs alter only the expected Hindi token totals in the retained traversal: Para 1 increases from 5,443 to **5,445** targets, and Para 2 from 5,543 to **5,547**. All individual gesture/highlight assertions remain in place.

Other completed gates:

- **82** Hindi validation tests: [executed results](hindi-validation-results.txt).
- **7** source-gloss mapping regressions, including changed-Arabic and shifted-coordinate rejection: [executed results](source-mapping-results.txt).
- The focused recovered-finding verifier: **259 ayahs / 819 clauses / 5,101 words / all 159 prior findings**: [results and reviewed scope hash](focused-verification.json).
- **163** core checks plus the repository's corpus and offline-content checks.
- All **6,236** Quran coordinates, **77,881** source word ranges and **31,180** archived full-translation records.
- Android API 35 Java compilation and real Android resource/manifest compilation: [complete log](whole-app-check.txt).

Run from the repository root:

```sh
python3 tools/build_content.py
python3 tools/validate_easy_hindi.py
python3 tools/test_easy_hindi_validation.py
python3 tools/test_quran_gloss_mapping.py
python3 docs/easy-hindi-reviews/juz-01-02-final-audit-2026-12-06/verify.py
```

For the whole-application gate, prepare the repository's offline Hadith pack as in CI and run `tools/check.py` with a complete Java 17+ JDK and the SDK 35 `android.jar` and `aapt2` paths. After these runs, only audit-completion metadata was finalized and the pack was rebuilt and validated again; [the exact metadata-only comparison](metadata-finalization.json) records that no tested verse, Java class or fixture changed. The standard offline CI workflow also runs the focused recovered-finding verifier. Its separate reader job builds the Quran database before running the complete native suite. The existing native-reader harness README describes preparing and running the native tests; the exact selected method list is in this review's native receipt.

## Reference material and limits

The comparison used canonical Tanzil Arabic and the repository's archived Hindi Omari, English Saheeh and Urdu comparison material as relevant. Targeted grammatical checks included Quranic Arabic Corpus analyses of [2:204](https://corpus.quran.com/treebank.jsp?chapter=2&verse=204&token=17), [2:236](https://corpus.quran.com/grammar.jsp?chapter=2&verse=236), and the nominalizing clauses listed in the Para 2 receipt. The affirmative fruit-provision context of 2:25 was additionally checked against [Al-Tabari's original Arabic text](https://quran.ksu.edu.sa/tafseer/tabary/sura2-aya25.html).

This is AI source comparison and software verification. Native tests run under Robolectric; no physical-device test or installation of an APK is claimed. The scope receipts describe precisely what was read and tested, rather than claiming infallible religious interpretation.
