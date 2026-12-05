# Para 7 · Arabic word selection and easy Hindi

The reading covers Al-Ma’idah 5:82–120 and Al-An‘am 6:1–110 in the Aaris Hindi edition, compared with the repository’s Tanzil Arabic. The 149 ayahs contain 2,774 numbered words. A separate four-word Bismillah appears before 6:1.

Changes affect 52 ayahs (18 in Al-Ma’idah and 34 in Al-An‘am). The main Hindi sentence changes in two places. In 5:82, both the second emphatic “you will certainly find” and the speakers’ emphatic “we” are now explicit. In 6:91, the plural demonstrative agrees with बातें. The other changes refine the selection, contextual meaning or teaching note.

| Tap | Result in the Hindi reader |
| --- | --- |
| 5:99 ٱلرَّسُولِ | Selects रसूल. عَلَى selects के ज़िम्मे and ٱلْبَلَـٰغُ selects पैगाम पहुँचा देना है. The negative and exception particles share सिर्फ़. |
| 5:110 بِرُوحِ / ٱلْقُدُسِ | The first selects रूह and के ज़रिए, the second selects पाक. |
| 5:117 قُلْتُ / لَهُمْ | Selects मैंने … कहा and उनसे respectively. |
| 6:48 نُرْسِلُ / ٱلْمُرْسَلِينَ | Selects हम … भेजते हैं and रसूलों को respectively. |
| 6:59 كِتَـٰبٍ / مُّبِينٍ | Selects एक … किताब and साफ़ respectively. |
| 6:109 وَأَقْسَمُوا۟ | Selects और वे … कसमें खाते हैं. The noun retains its own selection of कसमें. |

## Verification

At 360 px the baseline selected the wrong Arabic word for a touch on जो in 5:82 (expected word 15). Para 7 now uses the reader’s existing Hindi glyph hit test. The boundary test includes 6:110 and 6:111.

Using the repository's Robolectric Android API 35 harness, the Para 7 traversal exercises 2,774 body words, four opening words and 6,039 Hindi touch targets **at each of 360 and 510 px**. It checks the selected word ID, highlighted Hindi spans, displayed gloss and visible note. Twenty separate literal expectations check exact Hindi letters against hand-written examples. The source, packaged and exported datasets show the same 52 changed ayahs.

The Hindi pack builds and validates, and all 51 Hindi validator regressions pass. This was a single AI review with simulated native Android touches.

After preparing the [native reader harness](native-reader/README.md), select the two Para 7 methods with `-Dtest=ReaderHitTest#productionTapsForEveryJuzSevenWord+juzSevenSelectsPreciseHindiPhrases`.
