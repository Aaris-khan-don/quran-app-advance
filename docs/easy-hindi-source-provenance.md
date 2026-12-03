# Easy Hindi authoring: sources and fidelity rules

## Scope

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
