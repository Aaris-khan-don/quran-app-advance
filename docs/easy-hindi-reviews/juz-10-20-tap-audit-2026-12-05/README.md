# Juz 10–20: complete single-agent word, meaning and tap review

**Completed 5 December 2026, from `main` commit `9d4d14ec4e645fd2a61eac58c441443a153f8c07`.** The requested scope is **8:41 through 29:45 inclusive: 2,185 ayahs and 28,532 Arabic body words**. All were read sequentially by one assistant. No subagents were used. The 80 prefatory Bismillah touch targets in this scope were also exercised by the native reader test.

The app continues to use the existing **आसान हिंदी · Aaris** source, links, shared Hindi owners and Android reader. No production Android Java or tap system was replaced. An Arabic word may own several Hindi words or several separated fragments. Genuine idioms, compound meanings and compressed grammatical phrases remain grouped. Shared pronouns, prepositions, verbs and elliptical repetitions remain shared where the existing Hindi requires them.

## Sources and review method

The comparison used the repository's canonical **Tanzil Uthmani Arabic** and the archived **Fateh Muhammad Jalandhari Urdu**, at the same ayah coordinates:

- `source-vault/tanzil/quran-uthmani.txt`
- `source-vault/translations/urdu_jalandhari.json`

Their complete SHA-256 values are in [summary.json](summary.json). The Urdu archive SHA-256 is `48ba38d004f990c27cb15743b87ebdaa775ebd2f1bf5d70ada89d825b4b739e9`. No other scholar's Hindi translation was used for this pass. The edition's older, global provenance metadata remains historical; this audit's comparison sources are explicitly limited to Arabic and Jalandhari.

For every ayah, the assistant read its Arabic words, Urdu, existing Hindi, Hindi fragment owners, contextual/base meanings, and individual/group teaching notes. Findings were corrected only after examining the affected context. Correct multiword phrases were not reduced to one-word equivalents. The [74 sequential reading batches](reading-log.json) record each ayah once, with its word count and the row hash at reading time. Later repair hashes are retained separately: `readSha256` was not rewritten to pretend later edits already existed at initial reading.

The semantic reading and automated verification are distinct evidence. A successful structural or tap traversal does not establish the religious meaning of a translation. This is an AI source comparison, not a claim of human scholarly certification or infallibility.

## Scope and net changes

**861 source ayah rows changed; 1,324 source rows in scope remain unchanged as JSON values.** Link membership, phrase ownership, contextual meanings or notes changed for 2,987 Arabic word positions. This number includes affected group members and preserved notes; it is not a count of 2,987 independently wrong translations. Only four main Hindi paragraphs changed, listed below.

All source changes are inside 8:41–29:45. Canonical Arabic and the archived Urdu were not changed. The native regression suite also rechecked Juz 1–10 because its boundary overlaps Juz 10.

| Surah | Reviewed range | Ayahs | Arabic body words | Changed source rows |
| --- | --- | ---: | ---: | ---: |
| 8 | 8:41–8:75 | 35 | 644 | 3 |
| 9 | 9:1–9:129 | 129 | 2,498 | 26 |
| 10 | 10:1–10:109 | 109 | 1,833 | 61 |
| 11 | 11:1–11:123 | 123 | 1,917 | 85 |
| 12 | 12:1–12:111 | 111 | 1,777 | 62 |
| 13 | 13:1–13:43 | 43 | 854 | 25 |
| 14 | 14:1–14:52 | 52 | 830 | 24 |
| 15 | 15:1–15:99 | 99 | 655 | 25 |
| 16 | 16:1–16:128 | 128 | 1,844 | 60 |
| 17 | 17:1–17:111 | 111 | 1,556 | 50 |
| 18 | 18:1–18:110 | 110 | 1,579 | 52 |
| 19 | 19:1–19:98 | 98 | 961 | 32 |
| 20 | 20:1–20:135 | 135 | 1,335 | 40 |
| 21 | 21:1–21:112 | 112 | 1,169 | 45 |
| 22 | 22:1–22:78 | 78 | 1,274 | 34 |
| 23 | 23:1–23:118 | 118 | 1,050 | 25 |
| 24 | 24:1–24:64 | 64 | 1,316 | 35 |
| 25 | 25:1–25:77 | 77 | 893 | 35 |
| 26 | 26:1–26:227 | 227 | 1,318 | 40 |
| 27 | 27:1–27:93 | 93 | 1,151 | 46 |
| 28 | 28:1–28:88 | 88 | 1,430 | 38 |
| 29 | 29:1–29:45 | 45 | 648 | 18 |

## What was corrected

The changes repair complete meaning phrases, incorrect neighbouring owners, overbroad clause groups, omitted meaning-bearing fragments, contextual base meanings, and note visibility. Representative cases are:

| Reference / Arabic | Corrected behaviour |
| --- | --- |
| 9:97 `وَنِفَاقًا` | Keeps **और ईमान के दिखावे में** whole; the `वे` inside `दिखावे` no longer belongs to the later knowing verb. |
| 9:120 | Thirst, fatigue and hunger retain their own meanings within the long negative/exception construction. |
| 12:23 `رَبِّي` | The existing household-master meaning and teaching note now reach the Android popup for the individual member of its phrase group. |
| 16:61 `يَسْتَأْخِرُونَ` / `يَسْتَقْدِمُونَ` | **टाल सकते हैं** and **पहले ला सकते हैं** are connected to delaying and advancing respectively. |
| 16:76 `كَلٌّ` | The base/context is a **बोझ**, not the different Arabic word `كُلٌّ` meaning every/all. |
| 16:43 `رِجَالًا` | **मर्दों को** belongs to the men, while the exception's **ही** retains its own ownership. |
| 18:12 | Accurate reckoning and the length of the stay no longer exchange Hindi fragments. |
| 21:67 | The two separate occurrences of **तुम** correctly belong to worshipping and understanding. |
| 22:11 | **डगमगाते ईमान के साथ** remains a complete contextual rendering of the edge idiom. |
| 24:22 | The oath context includes the necessary **कुछ नहीं देंगे**, with the negation preserved. |
| 24:61 | The full **अपने ताऊ-चाचाओं के** remains visible, including the earlier explanation of paternal uncles. |
| 26:64 `ثَمَّ` | **वहीं**, with the base meaning **वहाँ**; it is not `ثُمَّ`, “then”. The complete scope contains one such `ثَمَّ` occurrence. |
| 27:15 | Preference, **बहुत-से**, and **बंदों से** have their correct owners. |
| 27:38 | **तुममें से कौन** is complete; its **से** does not move to the coming/before clause. |
| 28:10, 28:19 | Disclosure, its referent, the mother's heart, and the tyranny/country phrases have their own appropriate ranges. |
| 29:3, 29:11 | Allah, truthful people, liars/hypocrites and the showing of their true condition are no longer one entire-clause highlight. Existing explanatory notes remain visible. |
| 29:38, 29:40 | Thamud, ruined homes and the evidence are separated; repeated **जिन्हें** points to the intended clause. |

[corrections.json](corrections.json) indexes every changed ayah, its original/final hashes, affected word positions, changed fields and recorded reasons. [correction-history.json.gz](correction-history.json.gz) preserves the full before/after source rows for each successful repair transaction, including final note and repeated-occurrence corrections. The compressed file is deterministic; its uncompressed hash is recorded in the index.

### Four main Hindi paragraph corrections

The user subsequently authorized genuine meaning corrections. These are the only changes to `fullAyahEasy`; all other paragraph wording is retained.

| Ayah | Before → after | Reason |
| --- | --- | --- |
| 12:37 | **उसके बारे में** → **उसका मतलब** | `بِتَأْوِيلِهِ` conveys interpretation/meaning. The correction does not force one disputed referent for the pronoun. |
| 14:26 | **ज़मीन से जड़ समेत** → **ज़मीन के ऊपर से जड़ समेत** | Restores `فَوْقِ`; “जड़ समेत उखाड़ दिया गया” stays with the uprooting verb. |
| 19:82 | Removed the extra **और इन्हीं के विरोधी बन जाएँगे**; retained **और उनके विरोधी बन जाएँगे** once. | The source paragraph repeated the opposition clause, while Arabic/Urdu express it once. |
| 22:27 | **दूर-दराज़ के रास्तों … कुछ पैदल और कुछ दुबले ऊँटों** → **हर दूर-दराज़ रास्ते … पैदल और हर तरह के दुबले ऊँटों** | Restores both `كُلِّ` meanings and removes the unintended narrowing by “कुछ”. The complete before/after paragraphs are in `summary.json`. |

### Contexts deliberately retained

A difference from one Urdu phrasing alone was not treated as certain evidence of a Hindi error. The reading log records decisions, including 12:110's pronoun interpretation, 19:71's reaching/passing context, 21:87's constriction reading, 23:71's “truth”, 25:50's rainwater reference, 27:42's speaker ambiguity, and 27:43/27:60's valid contextual readings. At 28:48 the canonical Arabic `سِحْرَانِ` supports the existing “two magics” wording despite the Urdu's magician wording. The archived Urdu at 12:108 has an adjacent-verse duplication, and at 24:64 its ending differs from the canonical Arabic knowing attribute; the correct Arabic-compatible Hindi was retained. None of those archive differences was silently “fixed” by importing another Hindi edition.

## Existing notes remain available

The prior exporter stopped retaining authored individual meanings inside groups at 9:92. The supported range is now extended through 29:45. The existing Android parser and popup already support these members; no new UI system was needed.

The final comparison checks **333 original authored note records on 455 Arabic tap targets**. None is missing from the final shipped popup data. It found and repaired nine contextual-note regressions during group splitting, including the palm trees around the gardens at 18:32 and the Jahannam reference at 19:71. More specific explanations remain alongside the old valid note. Incorrect generated lexical assumptions, such as confusing `ثَمَّ` with `ثُمَّ`, were corrected rather than restored.

The final changed-row review also compared glosses with highlighted Hindi and checked newly introduced ownership boundaries inside Hindi words. It found and fixed the `दिखावे` split and wrong repeated-word occurrences. No new intra-word ownership boundary remains relative to the baseline.

## Verification on the final data

| Check | Result |
| --- | --- |
| Sequential source reading | 2,185 / 2,185 ayahs; 28,532 / 28,532 body words; no gaps or duplicate receipts |
| Full offline Hindi build | 6,229 authored ayahs + 7 existing Fatiha ayahs |
| Python alignment/release tests | 51 passed |
| Core checks | 163 passed; all 6,236 Quran coordinates and 31,180 archived translation coordinates verified |
| Native Android test suite | 10 methods; zero failures, errors or skips |
| Native Juz 10–20 traversal | 2,185 ayahs; 28,532 body + 80 opening touch targets; 16 group member meanings |
| Native Juz 1–10 regression traversal | 1,327 ayahs; 25,527 body + 28 opening touch targets; 30 group member meanings |
| Independent literal Hindi phrase expectations | 160 total: 86 earlier cases retained, 74 cases for this pass |
| Independent context/base/note expectations | 6 passed |
| Old authored note visibility | 333 notes on 455 targets; zero missing |
| Whitespace diff check | Passed |

The native test uses production reader Java, packaged assets, API 35, Robolectric's native text/graphics engine, actual `MotionEvent` taps, and bundled Amiri Quran at 48sp in a 510-pixel reader. It verifies exact Arabic word identity, the actually painted Hindi selection, popup gloss and visible member/group notes. Literal phrase expectations were selected from the Arabic/Urdu reading and original Hindi, not generated from the implementation's owners. Unique anchors disambiguate repeated Hindi words.

These are repeatable native Android tests, not manual taps on a physical phone. Other device widths, font sizes and gestures are not all covered. The two traversal ranges overlap, so their counts should not be added as unique reviewed ayahs.

The final method results, dependency versions, source/asset hashes and checks on the executed Java copy are in [native-verification.json](native-verification.json); concise execution output is in [validation-output.txt](validation-output.txt). Runtime inputs were not edited during that final native run. The older `native-reader/verification.json` remains an unchanged historical receipt.

Reproduce the native checks with the commands in [the native-reader instructions](../native-reader/README.md). Verify this audit's coverage, final source rows, old notes and tested file hashes with:

```bash
python3 docs/easy-hindi-reviews/juz-10-20-tap-audit-2026-12-05/verify_receipts.py
```

The existing GitHub `Verify offline content` workflow supplies the separate Android debug/release APK, lint and release bundle gates before merge. Its result is recorded on the pull request; this local report does not substitute a claim that local native text tests built every Android artifact.
