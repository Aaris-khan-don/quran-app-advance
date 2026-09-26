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

1. **Canonical Arabic core:** pinned Open-Hadith-Data supplies the local vocalized core-nine corpus.
2. **Bukhari/Muslim translation expansion:** a pinned, locally vendored
   `fawazahmed0/hadith-api` snapshot supplies Arabic witness editions plus English/Urdu editions.
   Translation rows are never joined by edition number alone because numbering schemes differ.
   The translated edition's Arabic row must uniquely match one canonical Arabic record before its
   translation is attached.
3. Bukhari English is attributed to Muhsin Khan and Muslim English to Abdul Hamid Siddiqui from
   pinned upstream edition metadata. Urdu attribution evidence is recorded separately in the source
   manifest; it is never inferred merely from popularity.
4. **Hindi and curated multilingual fallback:** official HadeethEnc snapshots remain the verified
   English/Urdu/Hindi translated encyclopedia lane. HadeethEnc records stay distinct unless an
   explicit source identity is available; no fuzzy narration-to-narration join is permitted.
5. Any translated row without an Arabic witness, any non-unique Arabic match, or any ambiguous
   identity is quarantined rather than displayed on a core record.
6. Grades remain attributed assertions with grader/source version; translation presence never
   changes a Hadith grade.

## Release selection

Normal releases are built entirely from checked-in local evidence:

```text
Open-Hadith-Data vocalized Arabic core
        + pinned Bukhari/Muslim Arabic-witness translation snapshot
        + HadeethEnc Arabic/English/Urdu/Hindi
        -> verified offline Hadith pack
```

A broken or incomplete source pack fails verification. There is no runtime translation fetch and no
silent downgrade to an unverified web source.

## Sunnah.com access

Sunnah.com is **not a dependency** for the app or release build. The earlier API-access request was
closed on 2026-09-26. A Sunnah.com source would be considered again only if a directly usable local
dataset with clear redistribution terms becomes available; Aaris does not scrape the website and
does not wait for API access.
