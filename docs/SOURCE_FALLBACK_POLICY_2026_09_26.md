# Aaris source fallback policy — 2026-09-26

## Core rule

Fallback means **another attributable source**, never a silent rewrite. Quran Arabic, Hadith Arabic,
translations, grades, explanations and references keep their own provenance. Popularity alone is
not treated as proof of correctness.

## Quran

1. **Canonical Arabic display text:** Tanzil Uthmani 1.1 remains the immutable bundled Quran spine.
2. **Independent verification lane:** the already checked-in Data Quran snapshot collected from
   Quran.com word data is compared ayah-by-ayah against Tanzil at build time.
3. A successful comparison records second-source agreement. A mismatch is fail-closed for that
   word/gloss alignment; the verifier never replaces or edits Tanzil text.
4. **Word tap and pronunciation are frozen to the existing semantic IDs**
   `Q:<surah>:<ayah>:W:<position>`. Second-source verification must not renumber words or alter
   `WordAudioPlayer` / `QuranAudioStore` addressing.
5. Ayah translations remain separate, complete, versioned editions. The user may choose among
   archived translators; no translation is presented as the Arabic Quran itself.
6. A future Quran Foundation/QUL source may be admitted only after its specific redistribution
   terms and version are recorded. It becomes another verifier/edition, not an overwrite.

## Hadith

Source priority is a provenance policy, **not an authenticity ranking**.

1. Pinned Open-Hadith-Data remains the vocalized Arabic core-nine spine.
2. Official HadeethEnc snapshots remain the verified multilingual translated encyclopedia lane
   (English, Urdu, Hindi), joined only by HadeethEnc's own numeric ID plus Arabic identity gate.
3. Complete third-party Bukhari/Muslim translations are bundled only when the underlying
   translation itself has an explicit redistribution/publication basis. An open-source wrapper,
   mirror or API license is not treated as permission for translator-owned text.
4. Machine-readable editions may be used as comparison/reference metadata, but their full text is
   not copied into the APK/source vault when translator or publisher redistribution rights are
   unclear.
5. Urdu/Hindi text is never filled by machine translation or by guessing a translator. Until a
   complete, named, redistribution-cleared edition is captured, HadeethEnc remains the trusted
   Urdu/Hindi lane.
6. HadeethEnc cross-language version drift is accepted only for the same official HadeethEnc ID
   when removing diacritics, punctuation and layout leaves an identical Arabic letter sequence.
   Any letter/word drift stays quarantined; no fuzzy similarity threshold is used.
7. HadeethEnc takhrij/source citations are preserved as record references, including Bukhari and
   Muslim attribution where the publisher supplies it.
8. Grades remain attributed assertions with grader/source version; translation presence never
   changes a Hadith grade.

## Release selection

Normal builds are network-free:

```text
pinned Open-Hadith-Data Arabic core
        + pinned HadeethEnc multilingual evidence
        -> verified offline Hadith SQLite pack
```

A broken, incomplete, hash-mismatched or identity-mismatched source fails the build. It never
silently falls back to a guessed narration or generated translation.

## Sunnah.com

Sunnah.com is **not a required source or runtime dependency**. The earlier API request
`sunnah-com/api#3930` was closed on 2026-09-26 and is not part of the release plan. The optional
API importer may remain as a maintainer utility, but releases do not wait for or depend on it.
