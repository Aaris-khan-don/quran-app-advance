# Arabic-verified multilingual Hadith translation snapshot

This directory is a checked-in, build-local snapshot acquired from the pinned
`fawazahmed0/hadith-api` Git commit recorded in `manifest.json`. English and Urdu
translations are retained only after deterministic Arabic identity mapping to Aaris's pinned
Open-Hadith-Data core. Normal app/content builds never contact GitHub, jsDelivr, Hugging Face,
or any Hadith API. Ambiguous mappings are withheld.

The current frozen snapshot contains **57,585 verified translation rows** across Bukhari, Muslim,
Abu Dawud, Tirmidhi, Nasa'i, Ibn Majah and Muwatta Malik. Stronger HadeethEnc translations and
the official Sunnah.com Bukhari sample remain higher-priority at pack-build time, so this source
is fallback-only and never overwrites a stronger translation for the same Hadith/language.

License/provenance evidence is archived beside the data: the upstream repository license,
references, and the same maintainer's Hugging Face dataset card declaring `cc0-1.0` and naming
the pinned GitHub repository as its source. Every normalized JSONL file is SHA-256 locked by
`manifest.json`.
