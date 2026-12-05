# Para 8 · Aaris easy Hindi and word selection

The review covers Al-An‘am 6:111–165 and Al-A‘raf 7:1–87. I read the Aaris verses and their Arabic-to-Hindi alignments against the repository’s Tanzil word sequence. For selected meanings I also consulted the bundled Jalandhari Urdu and Saheeh English. This was a single AI review.

Across 142 verses, 34 source records changed. Fourteen have changes to the main Hindi text. The other changes affect word selection, glosses or teaching notes. The four opening words before 7:1 have separate reader identities.

| Passage | Correction |
| --- | --- |
| 6:111 | At 360 px the original reader selected a neighboring word when tapping the Hindi negation न. It now selects مَا, word 13. |
| 6:116 | The negative and exception particles both select सिर्फ़. The intervening verb selects वे … के पीछे चलते हैं. |
| 6:125 | The paragraph, selection and note now agree on सज़ा for الرِّجْسَ in this passage, following the interpretation already used by the edition’s note and by Jalandhari. |
| 6:143–144 | The question now refers clearly to the young carried in the females’ wombs. |
| 6:164 | The six-word phrase now has separate links for हर, इंसान and जो कमाता है. The emphasis on उसी remains shared. |
| 7:5 | उनकी पुकार and उन्होंने कहा now select the corresponding noun and verb separately. |
| 7:43 | The Hindi preserves being made heirs of Paradise. The word for inheriting and the words about deeds have distinct tap targets. |
| 7:52 | ईमान वाले and लोगों के लिए have separate targets. |

The existing glyph-based Hindi tap handler now covers Para 8 through 7:87. Boundary assertions include 6:110, 6:111, 7:87 and 7:88.

## Verification

The production Android reader was exercised under Robolectric API 35 at 360 and 510 px. At **each width** the traversal checks 2,566 numbered Arabic words, four opening words and 5,590 linked Hindi touch targets. It checks the selected identity, painted Hindi spans, visible gloss and teaching note. Twenty-five separate expectations compare exact highlighted letters against specific Hindi phrases. The baseline failed the reverse tap on न at 6:111. All 51 Hindi validator tests passed on the revised pack.

To repeat the focused checks, prepare the [native reader harness](native-reader/README.md) and run Maven with `-Dtest=ReaderHitTest#productionTapsForEveryJuzEightWord+juzEightSelectsPreciseHindiPhrases+juzFiveRoutingKeepsNeighboringRangesUnchanged`.
