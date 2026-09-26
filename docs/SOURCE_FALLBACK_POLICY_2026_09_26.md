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

1. **Preferred acquisition:** official Sunnah.com API, only with an API key and applicable
   offline/redistribution permission evidence. Website scraping is not used.
2. Raw official responses are archived before normalization. Collection, book, chapter, Hadith
   number, language bodies, URNs, grades, source version and checksums are preserved.
3. The importer stores English, Urdu and Bangla in their stable source columns. Any additional
   official API language — including Hindi if Sunnah.com exposes it — is stored in the existing
   source-attributed translation layer, without a schema fork.
4. **Fallback when no official Sunnah pack is installed:** pinned Open-Hadith-Data supplies the
   core-nine Arabic corpus and official HadeethEnc snapshots supply their own English/Urdu/Hindi
   translated encyclopedia collection. These remain distinct evidence collections; no fuzzy
   narration-to-narration translation attachment is allowed.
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

## Sunnah.com access

Official API access was requested on 2026-09-26 in `sunnah-com/api#3930`. The API key must stay
outside Git and outside the Android APK. When permission is granted, acquisition is a maintainer-side
snapshot step; normal builds and runtime remain offline.
