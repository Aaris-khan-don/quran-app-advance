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

Source priority is a provenance-and-rights policy, **not an authenticity ranking**.

1. **Canonical Arabic core:** pinned Open-Hadith-Data supplies the local vocalized core-nine corpus.
2. **Verified multilingual lane:** official HadeethEnc snapshots supply source-attributed
   English, Urdu and Hindi translations as their own translated-Hadith collection. Language
   workbooks are joined only by HadeethEnc's own numeric ID plus its Arabic identity gate;
   mismatches are withheld.
3. Full Bukhari/Muslim translations from modern translators are **not copied merely because they
   are public on a website or GitHub**. A repository-level software licence does not prove that the
   repository author owns a third-party translator's text.
4. Every pack containing non-Arabic Hadith full text must declare `translation_rights.status =
   ADMITTED` and name source-specific evidence files. Those files must also be SHA-256 locked in
   the pack manifest. The build fails closed otherwise.
5. A future full Bukhari/Muslim translation may be admitted when Aaris has one of: an explicit
   compatible open licence from the translation rights holder, a verified public-domain edition
   with reliable machine-readable text and stable identity, or written redistribution permission.
6. Grades remain attributed assertions with grader/source version; translation presence never
   changes a Hadith grade.

## Release selection

Normal releases are built entirely from checked-in evidence:

```text
Open-Hadith-Data vocalized Arabic core
        + HadeethEnc Arabic/English/Urdu/Hindi
        + source-specific translation-rights evidence
        -> verified offline Hadith pack
```

A broken or incomplete source pack fails verification. A web-visible translation is never used as
an automatic fallback.

## Sunnah.com access

Sunnah.com is **not a dependency** for the app, normal build, or runtime. The API-access issue opened
during investigation was closed on 2026-09-26. The existing maintainer importer remains dormant and
can produce an admissible pack only when an operator supplies explicit offline/redistribution
permission evidence; website scraping is not used and the app does not wait for API access.

## Translation-source investigation note

The 2026-09-26 audit found that datasets based on the common fawazahmed0/Sunnah-aligned Bukhari and
Muslim translations provide useful edition metadata and Arabic alignment, but independent licence
catalogues describe the modern non-Arabic full-collection translations as translator-held
copyrighted text. They therefore remain research/metadata references, not distributable APK text.
HadeethEnc is the current admitted English/Urdu/Hindi source. Public-domain classical Arabic remains
separate from translation rights.

