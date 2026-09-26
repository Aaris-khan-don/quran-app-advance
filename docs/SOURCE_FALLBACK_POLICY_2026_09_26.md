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

1. **Offline core:** pinned Open-Hadith-Data supplies the core-nine Arabic corpus and official
   HadeethEnc snapshots supply their own English/Urdu/Hindi translated encyclopedia collection.
2. **Local Bukhari/Muslim translation lane:** a pinned, checked-in snapshot from
   `fawazahmed0/hadith-api` supplies additional English/Urdu editions for Bukhari and Muslim.
   Normal builds never fetch this data from the network.
3. Because the two corpora use different numbering schemes, translations are attached only after
   a **unique Arabic narration identity** match. Number-only and fuzzy joins are forbidden.
4. English translators are used only when named by the pinned upstream edition metadata
   (Bukhari: Muhsin Khan; Muslim: Abdul Hamid Siddiqui). Urdu translator names remain unknown
   where the upstream metadata says `Unknown`; Aaris must not infer or invent one.
5. HadeethEnc translations are joined across its language workbooks only by HadeethEnc's own
   numeric ID plus Arabic identity gate. Mismatches are quarantined.
6. Grades remain attributed assertions with grader/source version; translation presence never
   changes a Hadith grade.

## Release selection

The release builder already implements the desired failover:

```text
verified source-vault/hadith/active manifest
        -> build official active pack
otherwise
pinned Open-Hadith-Data + HadeethEnc
        -> build verified offline fallback pack
```

A broken or incomplete explicit pack must fail verification; it must not silently downgrade after
being selected.

## Sunnah.com

Sunnah.com is **not a release dependency**. The previous API-access request was closed on
2026-09-26. Aaris does not wait for Sunnah.com access and does not scrape the site. If a future
official downloadable snapshot with clear redistribution terms becomes available, it can be
reviewed as another source lane; until then the checked-in local sources above are used.
