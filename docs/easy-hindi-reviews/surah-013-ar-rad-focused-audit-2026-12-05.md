# Surah 13 (Ar-Ra'd) focused Hindi + tap audit — 2026-12-05

## Scope
- Reviewed Surah Ar-Ra'd 13:1–43, all 43 ayahs.
- Reviewed 854 canonical Arabic body words against the authored easy-Hindi layer.
- Checked source authoring, expanded export, compact Android runtime pack, grouped-word popups, Hindi reverse taps, reader touch gating, and 360 px / 510 px native-reader traversal.
- Comparison lanes: pinned Tanzil Uthmani 1.1, the repository's Quran.com word-by-word Hindi/English snapshot, QuranEnc hindi_omari, and QuranEnc english_saheeh.
- This is an engineering/editorial audit, not a human-scholar certification.

## Material findings and fixes

### 13:3 night/day direction
The previous Hindi said “वह दिन को रात से ढक देता है”, which reversed the roles of
`يُغْشِي ٱلَّيْلَ ٱلنَّهَارَ`. It now reads:

> वह रात को दिन पर छा देता है।

The three Arabic targets are separately routed:
- `يُغْشِي` → “वह … छा देता है”
- `ٱلَّيْلَ` → “रात को”
- `ٱلنَّهَارَ` → “दिन पर”

### Grouped Arabic word popups
Surah 13 had 48 multi-word alignment groups but only one authored per-member meaning override.
All 98 Arabic members inside those 48 groups now carry:
- their own base meaning,
- their own context meaning,
- a short teacher note explaining the member meaning inside the complete phrase.

The phrase remains grouped where Hindi/Arabic order or an idiom genuinely requires it, while an
Arabic tap no longer presents the whole phrase as though it were the meaning of one member.

Examples include:
- `زَوْجَيْنِ ٱثْنَيْنِ`
- `مِّنۢ بَيْنِ يَدَيْهِ`
- `أُو۟لَٰٓئِكَ لَهُمْ`
- `أَن يُوصَلَ`
- `وَلَا يَزَالُ`

### Ownerless Hindi words
The focused scan found 13 Hindi content fragments with no Arabic tap owner. After review, the
display/linking was rewritten or assigned only where semantically defensible. The reviewed Surah 13
pack now has zero alphabetic/numeric Hindi fragments with a null owner.

Notable cleanups:
- 13:8 uses punctuation instead of an extra unlinked “कि”.
- 13:9 removes ownerless copular filler while keeping the meaning.
- 13:10 removes the explanatory insertion “अल्लाह के ज्ञान में”; the Arabic construction itself is
  rendered as everyone being alike in this respect.
- 13:16 avoids an ownerless relative “जो” by starting the protectors as the next Hindi sentence.
- 13:17 routes “वह” back to the foam it refers to.
- 13:31 routes the supplied understood apodosis to the Qur'an target and retains the existing
  editorial explanation that the Arabic answer is understood.
- 13:33 keeps the Arabic rhetorical ellipsis rather than inserting an untappable comparison.
- 13:34 now says “अल्लाह से उन्हें बचाने वाला कोई नहीं”, avoiding the extra ownerless “की सज़ा”.
- 13:42 uses punctuation instead of two added unlinked “कि”.

## Reader fix
`QuranText.useHindiWordTouches` previously enabled precise Hindi single-tap only through 12:52
(and separately for Surah 31). Surah 13 therefore fell back to the long-press path even though its
alignment data was present.

After this audit, precise Hindi single-tap is enabled for all of Surah 13 only. The unaudited
12:53–12:111 range and Surah 14 remain outside this gate.

## Regression coverage
Added validation that:
- all 48 groups / 98 group members have non-empty individual meaning, context, and note;
- every alphabetic/numeric Hindi fragment in Surah 13 has a positive tap owner;
- the corrected 13:3 night/day wording ships in the compact pack;
- the 13:34 wording no longer contains the added “अल्लाह की सज़ा से”.

Added native Android reader tests that:
- verify the Surah 13 single-tap gate boundaries;
- verify exact reverse-tap targets for 13:3 “रात को” and “दिन पर” and 13:10 “सब बराबर हैं”;
- verify a grouped Arabic member shows only its own meaning/underline;
- traverse all 43 ayahs / 854 Arabic body words, the 4-word opening Bismillah, and all 1,845 linked Hindi word touch targets at both 360 px and 510 px widths.

## Counts after review
- Ayahs: 43
- Arabic body words: 854
- Opening Bismillah words: 4
- Multi-word groups: 48
- Group members with individual reviewed meanings: 98
- Alphabetic/numeric Hindi fragments with null tap owner: 0
