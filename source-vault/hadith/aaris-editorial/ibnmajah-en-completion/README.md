# Ibn Majah English completion overlay

This frozen offline overlay fills the **36** Ibn Majah records that remained without English after
the verified HadeethEnc / CTAN / other source-backed fallback layers.

The target is the pinned local `mhashim6/Open-Hadith-Data` Ibn Majah edition at commit
`1515f6cba21efed20d8916bf55acef1dffa0d2d5` (4,332 records). The exact covered local record
numbers are:

`43, 72, 316, 444, 588, 826, 839, 1094, 1215, 1430, 1448, 1619, 1620, 1642, 1726, 1918, 1919, 1945, 2070, 2071, 2481, 2488, 2532, 2612, 2686, 2687, 2713, 2811, 2843, 2844, 3432, 3574, 3575, 3577, 4227, 4303`

## What these rows are

They are **Aaris project-authored editorial English renderings** tied to the immutable local Arabic
record numbers. They are not presented as an official Sunnah.com, Darussalam, HadeethEnc, CTAN,
or other external-edition translation, and they never transfer an external grade.

The layer is fallback-only: if a higher-priority verified English translation is present for a
record, that source wins and the editorial row is counted as an overlap instead of being installed.

## QA and provenance

Where corresponding material is available, wording and segmentation were cross-checked against the
public-domain `fawazahmed0/hadith-api` branch `1` and the already-pinned CTAN hadith v1.1.0 source.
Those sources are QA evidence, not the numbering authority for this 4,332-record local edition.

Every English body is SHA-256 locked to its target record number in `manifest.json`. Normal
preparation, Android builds, search, and reading are fully offline.
