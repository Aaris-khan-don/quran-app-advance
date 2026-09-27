# Ibn Majah English completion overlay

This local source-vault overlay fills the exact Ibn Majah records left without English after the normal HadeethEnc/CTAN fallback lanes.

- Scope: exactly 36 pinned local Ibn Majah records.
- Goal after installation: 4,332 / 4,332 local Ibn Majah records have user-visible English.
- Primary wording source: CTAN hadith v1.1.0 / its declared Public-Domain Hadith text data.
- Split/merge handling is explicit and edition-boundary aware; no semantic or AI record matching is used.
- A small set of source continuations/gaps uses clearly labelled AI-assisted literal editorial English derived from the pinned local Arabic and cross-checked against public references.
- Those literal rows are not attributed to a named translator.
- This is fallback-only: a higher-priority sourced English translation always wins.
- Normal Android/content builds use only these checked-in files and never contact the network.

The complete source/mapping inventory is in `manifest.json`.

The seven rows containing an AI-assisted literal component are cross-checked against their exact Sunnah.com Ibn Majah record pages listed in `manifest.json`; those pages are reference evidence only, not a claim that the AI wording is Sunnah.com's translation.

The final verifier rechecks the exact 36-record set, frozen snapshot hash, pinned local Arabic identity, and 4,332/4,332 Ibn Majah English coverage.

Merged local records are displayed as separate paragraphs. Source punctuation and quote defects are normalized for readability. If a repair adds wording missing from the published English, it is explicitly labelled AI-assisted and tied back to the pinned Arabic plus the matching Sunnah.com record page.
