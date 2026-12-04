# Easy Hindi authoring: sources and fidelity rules

## First release scope: surahs 1–10

The requested expansion covers Al-Baqarah through Yunus, surahs 2–10: 1,466
ayahs. Al-Fatihah is the existing seven-ayah pack. This document records source
availability and authoring rules. The separate records in `easy-hindi-reviews/`
describe actual authoring, comparison, correction and review coverage; structural
validation is not a substitute for that review.

| Surah | Ayahs | Canonical body words |
| --- | ---: | ---: |
| 2 | 286 | 6,117 |
| 3 | 200 | 3,481 |
| 4 | 176 | 3,747 |
| 5 | 120 | 2,804 |
| 6 | 165 | 3,050 |
| 7 | 206 | 3,320 |
| 8 | 75 | 1,234 |
| 9 | 129 | 2,498 |
| 10 | 109 | 1,833 |
| **Total** | **1,466** | **28,084** |

Word counts use `source_words()` from `tools/build_content.py`, with prefatory
Bismillah words excluded from the body of first ayahs. They therefore describe
the app's canonical word coordinates, not every other publisher's tokenization.

## Pinned sources

No source-vault edition is rewritten to create the independent easy Hindi layer.
Ordinary app builds continue to use the checked-in sources without network calls.

| Purpose | Source in the vault | Provenance / conditions |
| --- | --- | --- |
| Canonical Arabic and display offsets | `source-vault/tanzil/quran-uthmani.txt` | Tanzil Uthmani 1.1; SHA-256 `4b91f9e6e8ac645d039e4ed85b3be492e795232a31cd22d668ac58238722e26f`; preserve text verbatim and existing attribution. |
| Jalandhari reading reference | `source-vault/translations/urdu_jalandhari.json` | Fateh Muhammad Jalandhry, Tanzil `ur.jalandhry`, archived mirror revision `47ca096b0976443ba2eab2e45cdf0fb4096a2610`; SHA-256 `48ba38d004f990c27cb15743b87ebdaa775ebd2f1bf5d70ada89d825b4b739e9`. |
| Independent whole-ayah comparison | `source-vault/translations/hindi_omari.json`, `urdu_junagarhi.json`, `english_saheeh.json` | Existing QuranEnc editions; original publisher/version metadata and hashes remain in the translation manifest. |
| Word-coordinate comparison | `source-vault/data-quran/word/word.json`, `word-text/uthmani-qurancom.json` | Existing Data-Quran/Quran.com word coordinates are a comparison lane. Tanzil remains the displayed Arabic authority. |
| Existing source gloss references | `source-vault/data-quran/word-translation/{hi,ur,en}-qurancom.json` | Imported values remain unchanged and retain their existing source identity; they are not an independently reviewed Aaris translation. |

Official reference pages checked on 2026-12-03:

- Tanzil Arabic text license: <https://tanzil.net/docs/Text_License>.
- Tanzil translation catalogue and conditions: <https://tanzil.net/trans/>.
- Jalandhari reference text: <https://tanzil.net/trans/ur.jalandhry>.
- Quran.com identification of the Jalandhari edition:
  <https://quran.com/2/translations/ur-fatah-muhammad-jalandhari>.
- QUL Hindi word-by-word documentation:
  <https://qul.tarteel.ai/resources/translation/44/docs>.
- QUL Hindi word-by-word rights page:
  <https://qul.tarteel.ai/resources/translation/44/licence>.

Tanzil permits non-commercial use of the listed translations and asks users to
obtain translator/publisher permission for commercial use. The project's
existing `NON_COMMERCIAL_PREVIEW` scope is recorded in the source vault. The
new independent Hindi text must not be attributed to Jalandhari as if it were
his own translation.

The archived Data-Quran licence is CC BY-NC-ND 4.0 and expressly restricts
publishing translated, revised, annotated or elaborated derivatives. Its
existing glosses must not be globally substituted and relabelled as new
authored content. QUL's official Hindi word-by-word rights page says it does
not have copyright information for that resource; an unrelated mirror's MIT
label does not establish unrestricted rights to upstream translations.

## Source gaps that cannot be hidden

Within surahs 2–10, 2,566 aligned Hindi source glosses contain missing markers.
Many function-word meanings are incorporated into a neighbour's gloss. An
empty source gloss is therefore neither a safe empty user-facing meaning nor
permission to manufacture a position-based Hindi link.

The existing strict word comparison fails on three ayahs:

| Ayah | Difference | Required treatment |
| --- | --- | --- |
| 2:181 | The comparison source combines `بَعْدَ مَا` into one entry; canonical Tanzil has two words. | Keep the two canonical IDs. Author their Hindi links against those IDs explicitly. |
| 5:52 | The comparison entry for `دَآئِرَةٌ` contains an internal space in its Arabic spelling. | Retain canonical Arabic. Review the word directly; never shift neighbouring IDs. |
| 8:6 | The comparison source combines `بَعْدَ مَا` into one entry. | Keep canonical token boundaries and independently author the links. |

## Independent authoring and review

Read the Arabic and the whole-ayah references before writing fresh, fluent
Devanagari Hindustani. Write the complete ayah first, then its meaningful
clauses and word links. A list of word glosses is not a whole-ayah translation.

The language should be understandable to a young teenager, using ordinary
words while preserving familiar Islamic terms. Keep the speaker, addressee,
negation, quantity, conditions, exceptions and comparisons intact. The
reader-facing paragraph has no bracketed explanations or footnote markers.
Explanatory teacher notes are separate from that paragraph and must not add
unfounded reasons or stories.

The prompt's suggested replacements are context dependent. `إِنَّ` should not
automatically become a new command to believe; use natural emphasis appropriate
to the sentence. `كَثِيرًا` denotes a large amount and does not by itself assert
"most" or a majority. In 49:12, *suspicion* should not be expanded into all
misunderstandings. In 36:39, the comparison is with an old curved date-cluster
stalk, not an unspecified tree branch. These examples are language guardrails,
not additions to the requested 2–10 scope.

Clause boundaries are meaning-based reading aids. A waqf sign is evidence to
consider, not a command to split at every marker or before every conjunction.
Do not claim a UI chunk boundary is a recitation ruling. Prefer complete small
thoughts, with a connector at the beginning of the next thought when the
sentence actually has one.

Arabic IDs are canonical `Q:surah:ayah:W:position` IDs with one-based body
positions. One Arabic token may link to several separated Hindi spans. Hindi
span order follows natural Hindi, not Arabic token order. The same ID carries
the same colour in both scripts. Do not silently invent a one-to-one mapping
where a grammatical relationship requires a group; represent or review that
relationship explicitly.

Structural coverage, hashes and valid JSON do not establish semantic accuracy.
Track which ayahs actually received source reading, independent rewriting and
review. Do not label an unreviewed row as checked merely because it passes a
schema validator.

## Additional references used for difficult words and context

- Sahih al-Bukhari 4505 and 4507, the reported context and elderly-person
  discussion around 2:184: <https://sunnah.com/bukhari:4505> and
  <https://sunnah.com/bukhari:4507>.
- Sahih al-Bukhari 4623, Said ibn al-Musayyab's definitions of the animal-custom
  terms in 5:103: <https://sunnah.com/bukhari:4623>. These definitions are
  attributed to the narrator's explanation, not silently presented as a direct
  prophetic quotation or the only historical formulation.
- Sahih Muslim 1218a, the separate non-severe restriction used in a teaching
  note for the selected traditional reading of 4:34:
  <https://sunnah.com/muslim:1218a>.
- Lane's Arabic-English Lexicon, the original lexical entry for `برص` used to
  describe 3:49 and 5:110 without asserting a specific modern medical diagnosis:
  <https://www.arabic-english-dictionary.com/content/02_b/073_brs> and
  <https://www.laneslexicon.com/word/برص/n2287>.

The Quran remains the translation source. These references inform explicitly
separate context notes and recorded interpretation choices; they do not license
adding an unsupported story to the verse paragraph.

## Extension: Hud through Ta-Ha, surahs 11–20

The continuation requested on 2026-12-04 adds 1,010 ayahs and 13,308 canonical
Arabic body words. The accepted first ten surahs, the canonical Quran text and
all archived translation editions remain unchanged. The resulting edition
covers 2,483 ayahs through Ta-Ha 20:135, with 41,421 canonical body words.

| Surah | Ayahs | Canonical body words |
| --- | ---: | ---: |
| 11 — Hud | 123 | 1,917 |
| 12 — Yusuf | 111 | 1,777 |
| 13 — Ar-Ra'd | 43 | 854 |
| 14 — Ibrahim | 52 | 830 |
| 15 — Al-Hijr | 99 | 655 |
| 16 — An-Nahl | 128 | 1,844 |
| 17 — Al-Isra | 111 | 1,556 |
| 18 — Al-Kahf | 110 | 1,579 |
| 19 — Maryam | 98 | 961 |
| 20 — Ta-Ha | 135 | 1,335 |
| **Extension total** | **1,010** | **13,308** |

### Fresh Jalandhari source comparison

The full Urdu source was fetched again from
<https://tanzil.net/trans/ur.jalandhry> on 2026-12-04 in the user's time zone.
The retrieved file SHA-256 is
`c7e982b49b5e6f275559985caaf24f5e0136950f73f50f1a6c6f6a5281617c6a`.
Every requested row from 11:1 through 20:135 matches the existing pinned
Jalandhari archive exactly. The complete fresh corpus has 24 differences outside
this requested range; those differences do not authorize changing the preserved
editions or the completed first-ten-surah layer. The retrieval record retains
the compared coordinates and both source identities.

Identical copies can share a transcription problem. In the electronic
Jalandhari row for 11:108, part of the sentence is repeated and the ending of
11:107 is also included. Canonical Arabic 11:108 has neither that duplication
nor the carried-over sentence. The new independent Hindi follows the canonical
Arabic: the happy ones in Paradise, the stated duration and exception, and the
unending gift. The original Urdu archive is preserved rather than silently
edited. This source discrepancy is recorded in the ayah's editorial notes and
the source review record.

At 12:111 the supplied Jalandhari wording does not separately express canonical
`وَتَفْصِيلَ كُلِّ شَىْءٍ`. The original Hindi retains that meaning as “हर बात का
खुला बयान”. This is documented as a difference in reference coverage; it is not
treated as proof that the archive was corrupted. Arabic remains the primary
text for the independently authored Hindi.

### Authorship and semantic review coverage

Agent 1 (`source_reader`) read every canonical Arabic ayah and actual fetched
Jalandhari reference in the extension, together with the full Hindi, manual
word/phrase links, teacher summary and clause notes. For Hud and Yusuf this was
the author's own source-based drafting pass. For surahs 13–20 it was an
independent source comparison of the draft-support agent's work. These are
different kinds of review and are identified separately in the source record.

The language work was divided as follows:

| Scope | Initial Hindi draft | Source stage | Language stage |
| --- | --- | --- | --- |
| 11–12: 234 ayahs | Agent 1 | Agent 1's Arabic-based authoring with Jalandhari comparison | Agent 2 (`language_editor`) independently reread sources and simplified the Hindi. |
| 13–17: 433 ayahs | Draft-support agent | Independent Agent 1 source and link review | Agent 2 independently reread sources and simplified the Hindi. |
| 18–20: 343 ayahs | Draft-support agent | Independent Agent 1 source and link review | The original draft-support agent reread the source-approved text and sources for a returned readability pass. This was not a second independent language author. |

The root final-review pass reads every final Hindi paragraph and teaching
summary, with source rereads and targeted checks of difficult interpretations,
local notes and links. Its exact reviewed rows and hashes are recorded
separately. This is not a claim that the root performed a new word-by-word
scholarly source audit of all 1,010 verses. Language simplification preserves
speaker, condition, quantity, imagery and negation; all stages remain AI
editorial work, without human scholarly certification.

The root also supplied optional readability proposals for parts of Al-Isra;
the language editor independently checked those proposals against stage-one
sources before accepting or revising them, and the root then reread the final
output. These proposals are recorded as editorial assistance, not as a
substitute for the independent second review.
The source record `easy-hindi-reviews/surahs-11-20-source-review.json` records
all 1,010 source-stage rows, per-batch input/output and source-subset hashes,
and per-row hashes. The historical language record named
`surahs-11-20-language-review.json` covers only Agent 2's actual 11–17 rows;
`surahs-18-20-language-review.json` covers the draft author's returned pass.
Their recorded coordinates, rather than their filenames, determine coverage.
Historical input hashes identify the snapshots actually read. Later accepted
summary corrections are supplemental review events, not grounds for rewriting
an earlier input hash. The root acceptance record and generated manifest pin
the final combined source and runtime bytes. Structural success alone never
counts as semantic review.

The first-ten-surah language rules above continue unchanged. The Hindi is an
original Arabic-based Aaris layer, with Jalandhari as a named comparison
reference. It is not relabeled as Jalandhari's own Hindi translation.

### Additional interpretation references for this extension

- Hud 11:109: the object of doubt concerns the false worship described in the
  surrounding passage, not a command to affirm the worshipped objects. Ibn
  Kathir makes the context of ancestral imitation explicit:
  <https://quran.com/hud/109/tafsirs/en-tafisr-ibn-kathir>.
- Yusuf 12:110: the different readings and pronoun interpretations are
  discussed in Ibn Kathir's commentary, including the interpretation that the
  people thought their messengers had not told the truth:
  <https://quran.com/yusuf/110/tafsirs/en-tafisr-ibn-kathir>.
  Aisha's explanation is recorded in Sahih al-Bukhari 3389 and 4695:
  <https://sunnah.com/bukhari:3389> and <https://sunnah.com/bukhari:4695>.
- Ar-Ra'd 13:3–4: Ibn Kathir's explanation supports night covering day,
  two kinds of fruit, and palms sharing a stem/root versus growing separately.
  These choices are recorded where the Jalandhari comparison uses different
  wording; no botanical sex theory is added:
  <https://quran.com/ar-rad/4/tafsirs/en-tafisr-ibn-kathir>.
- Ar-Ra'd 13:31: the final language pass supplies the conditional conclusion
  “तो वह यही क़ुरआन होता” as unlinked contextual wording. Jalandhari puts that
  completion in parentheses and Ibn Kathir explains it explicitly. It is not
  assigned invented Arabic word coordinates:
  <https://quran.com/ar-rad/31/tafsirs/en-tafisr-ibn-kathir>.
- Ibrahim 14:5: the separate note on Allah's days follows the commentary's
  account of favors and deliverance; the verse keeps the days wording:
  <https://quran.com/ibrahim/5/tafsirs/en-tafisr-ibn-kathir>.
- Ibrahim 14:43: the fixed, unblinking gaze and empty hearts are explained as
  the scene of terror, not a medical diagnosis:
  <https://quran.com/ibrahim/43/tafsirs/en-tafisr-ibn-kathir>.
- Ibrahim 14:50: `قطران` is rendered tar/pitch, “तारकोल”, with a local word
  override. Ibn Kathir describes the coating substance and also reports a
  different heated-metal reading. Jalandhari's “گندھک” means sulphur and is
  explicitly recorded as a substantive comparison difference:
  <https://quran.ksu.edu.sa/tafseer/katheer/sura14-aya50.html>.
- Al-Hijr 15:12–13: the disbelief antecedent and the established dealing with
  earlier peoples are supported by Ibn Kathir. The message referred to in
  15:13 is made clear so that its pronoun is not read as belief in disbelief:
  <https://quran.com/al-hijr/12/tafsirs/en-tafisr-ibn-kathir>.
- Al-Hijr 15:15 and 15:22: the commentary records impaired/dazed vision and
  the rain-bearing or fertilizing senses of the winds. The selected rain
  context follows Jalandhari; the water-reserve statement is not converted
  into a claim that people cannot store water:
  <https://quran.com/al-hijr/15/tafsirs/en-tafisr-ibn-kathir> and
  <https://quran.com/al-hijr/22/tafsirs/en-tafisr-ibn-kathir>.
- Al-Hijr 15:27: As-Sa'di explains `السموم` as intensely hot fire, supporting
  “झुलसाने वाली”. Jalandhari's smokeless-fire rendering also has exegetical
  support and is not labelled an error:
  <https://quran.ksu.edu.sa/tafseer/saadi/sura15-aya27.html> and
  <https://quran.com/al-hijr/27/tafsirs/en-tafisr-ibn-kathir>.
- Al-Hijr 15:29: Al-Qurtubi explains the spirit as a created thing attributed
  to its Creator in honor. The separate runtime note on “अपनी रूह” prevents
  reading it as a physical part of Allah:
  <https://quran.ksu.edu.sa/tafseer/qortobi/sura15-aya29.html>.
- Al-Hijr 15:41: At-Tabari records `علي` in the sense of `إلي`, supporting
  the selected Jalandhari reading of the path to Allah. Other translated
  readings are disclosed in editorial notes:
  <https://quran.ksu.edu.sa/tafseer/tabary/sura15-aya41.html>.
- Al-Hijr 15:76 and 15:90–91: the accessible route, punishment-warning
  context, and partial acceptance of scripture are checked in Ibn Kathir.
  The contextual “सज़ा” in 15:90 remains unlinked, following Jalandhari;
  alternative readings are not silently combined:
  <https://quran.com/al-hijr/76/tafsirs/en-tafisr-ibn-kathir> and
  <https://quran.com/al-hijr/90/tafsirs/en-tafisr-ibn-kathir>.
- Al-Hijr 15:99: the commentary supports the contextual death reading of
  `اليقين`. The base sense and local meaning are distinguished in a runtime
  word note; no permission to end worship on reaching spiritual certainty
  is implied:
  <https://quran.com/al-hijr/99/tafsirs/en-tafisr-ibn-kathir>.
- Al-Isra 17:16: Ibn Kathir records the command-to-obey understanding alongside
  other explanations of `أمرنا`. Explanatory words in a comparison translation
  must not be silently made part of the Arabic verse:
  <https://quran.com/al-isra/16/tafsirs/en-tafisr-ibn-kathir>.
- Maryam 19:58: Ibn Kathir explains the later prophets as descendants of the
  people carried with Noah. The Hindi repeats the implied descendant noun as
  supplied context, keeping the carried ancestors distinct from their later
  descendants. Root and Source 1 independently read the primary explanation;
  the original shorter Jalandhari wording remains unchanged:
  <https://quran.com/maryam/58/tafsirs/en-tafisr-ibn-kathir>.
- Ta-Ha 20:130: Ibn Kathir discusses the times of praise and alternative
  prayer explanations. The main Hindi keeps the verse's general ends-of-day
  language; Jalandhari's parenthetical noon/Zuhr identification is not inserted
  as an explicit word in the verse:
  <https://quran.com/taha/130/tafsirs/en-tafisr-ibn-kathir>.

Selected readings and differences from a comparison edition belong in each
row's `editorialNotes` and separate teaching notes. They do not appear as
brackets or footnote markers inside the reader's Hindi paragraph.

## Extension through Ar-Rum: surahs 21–30

Version 1.2.0 adds the following 986 ayahs and 11,394 canonical body words.
The accepted 1–20 editable, runtime and expanded ayah files are preserved.
Surah 20 was included in an independent continuity reread because the request
specified 20–30; its 135 ayahs were already present in the accepted edition.

| Surah | Ayahs | Canonical body words |
| --- | ---: | ---: |
| 21 Al-Anbiya | 112 | 1,169 |
| 22 Al-Hajj | 78 | 1,274 |
| 23 Al-Muminun | 118 | 1,050 |
| 24 An-Nur | 64 | 1,316 |
| 25 Al-Furqan | 77 | 893 |
| 26 Ash-Shuara | 227 | 1,318 |
| 27 An-Naml | 93 | 1,151 |
| 28 Al-Qasas | 88 | 1,430 |
| 29 Al-Ankabut | 69 | 976 |
| 30 Ar-Rum | 60 | 817 |
| **Extension total** | **986** | **11,394** |

### Fresh Jalandhari retrieval

The complete 6,236-ayah text at <https://tanzil.net/trans/ur.jalandhry> was
retrieved on 2026-12-04. Its SHA-256 is
`c7e982b49b5e6f275559985caaf24f5e0136950f73f50f1a6c6f6a5281617c6a`.
Every one of the 1,121 requested 20–30 Urdu entries matched the existing
archive as an exact Unicode string. The full fetched corpus also has differences
outside this scope; these are recorded without changing any archived edition.
See `easy-hindi-reviews/21-30-source-retrieval.json` for coordinates and method.

Matching two electronic copies does not establish that their wording covers
every Arabic word. The source and error reviews record omitted or conflicting
wording, including the fear alongside hope in 21:90, the mother and son as a
sign in 21:91, relatives in 24:31, the unmarried people in 24:32, the mirage in
24:39, knowing in 24:64, warning the worlds in 25:1, the messenger noun in
26:107 and 26:143, the purposeless activity in 26:128, and the plotting in
27:50. The independent Hindi follows the canonical Arabic in these places.
These findings concern the checked electronic reference, not a claim about
every printed Jalandhari edition. The original Urdu files remain unchanged.

### Review roles and evidence

Three agents have distinct responsibilities: fresh source retrieval and source
comparison, easy Hindi editing, and independent error review. Drafting was
shared: the root authored 21–24, the source reader authored 25–26, and the
Hindi editor authored 27–30. Each author's own source or readability pass is
distinguished from an independent review. The source reader independently
compares the other 682 new rows; the Hindi editor reads all 986 rows, with its
own 310-row drafting/returned pass identified separately; the error reviewer
independently checks all 986 new rows and the preserved 135 rows of surah 20.
The review records describe actual completed coverage and later changed-row
checks, with input snapshots kept distinct from final accepted hashes.

- `20-continuity-independent-review.json`: the preserved Ta-Ha reread.
- `21-30-source-authoring.json`: source reader's own 25–26 drafting receipts.
- `21-30-source-author-return.json`: source author's returned check of changes
  to those 304 rows, explicitly separate from independent review.
- `21-30-independent-source-review.json`: source comparison of other authors.
- `21-30-language-review.json`: Hindi reading and simplification coverage.
- `21-30-independent-review.json`: independent error review and correction closure.
- `21-30-integration-review.json`: release integration, final hashes and preservation.

All filenames above are under `docs/easy-hindi-reviews/`. The source review
reads the actual Arabic and freshly retrieved Urdu alongside the Hindi,
conditions, quantities, speakers, summaries, authored links and separate notes.
Final changed-row checks prevent a correction made after the original pass
from being silently covered by an obsolete snapshot. These remain AI editorial
reviews; the release does not claim human scholarly certification.

### Interpretation references in this extension

Selected readings are documented in the affected rows and review records.
The following primary commentary pages inform specific checks:

- Al-Anbiya 21:65: the reversal after briefly admitting wrongdoing and the
  related lowered-head explanation are discussed in Ibn Kathir:
  <https://quran.com/al-anbiya/65/tafsirs/en-tafisr-ibn-kathir>.
- Al-Anbiya 21:87: `نقدر` is understood as constraining or placing in distress;
  the Hindi does not turn it into a denial of Allah's power:
  <https://quran.com/al-anbiya/87/tafsirs/en-tafisr-ibn-kathir>.
- Al-Anbiya 21:95: the return is contextualized as return to worldly life,
  with the supplied context kept separate from Arabic word coordinates:
  <https://quran.com/al-anbiya/95/tafsirs/en-tafisr-ibn-kathir>.
- Al-Hajj 22:15: the rope image is a rhetorical challenge in the passage;
  the selected reading and pronoun context are explained separately:
  <https://www.alim.org/quran/tafsir/ibn-kathir/surah/22/15/> and the Arabic
  commentary at <https://quran.ksu.edu.sa/tafseer/katheer/sura22-aya15.html>.
- Al-Furqan 25:50: the selected rain/water antecedent follows the surrounding
  verses and Ibn Kathir. The Urdu comparison's Quran parenthesis is a different
  interpretive choice, rather than a missing Arabic word:
  <https://quran.com/al-furqan/50/tafsirs/en-tafisr-ibn-kathir>.
- Ash-Shuara 26:193, 26:219 and 26:225: separate notes explain the trustworthy
  Spirit as Jibril, the prayer context of movement among those prostrating, and
  the poets' wandering valleys as an image of ranging through subjects and
  claims. Literal images and explanatory notes stay distinguishable:
  <https://quran.com/ash-shuara/193/tafsirs/en-tafisr-ibn-kathir>,
  <https://quran.com/ash-shuara/219/tafsirs/en-tafisr-ibn-kathir> and
  <https://quran.com/ash-shuara/225/tafsirs/en-tafisr-ibn-kathir>.
- An-Naml 27:25: the negative-result reading follows the preceding account
  of being turned away from the path; the Urdu comparison uses a question:
  <https://quran.com/an-naml/25/tafsirs/en-tafisr-ibn-kathir>.
- Al-Qasas 28:88: the Face wording is retained while its explained reference
  to Allah Himself appears in a separate note:
  <https://quran.com/al-qasas/88/tafsirs/en-tafisr-ibn-kathir>.
- Al-Ankabut 29:3 and 29:11: the testing and making known of truthful,
  believing or hypocritical people is distinguished from implying that
  Allah lacked prior knowledge:
  <https://quran.com/al-ankabut/3/tafsirs/en-tafisr-ibn-kathir> and
  <https://quran.com/al-ankabut/11/tafsirs/en-tafisr-ibn-kathir>.
