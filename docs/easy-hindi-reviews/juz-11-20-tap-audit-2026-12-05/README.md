# Aaris Hindi tap and contextual meaning audit — Juz 11–20

**Status: in progress. Not merged.** The requested batch is 9:93–29:45: 2,058 ayahs, 26,143 canonical Arabic body words, plus 80 opening Bismillah words.

This work starts from main commit `9d4d14ec4e645fd2a61eac58c441443a153f8c07`, after the completed Juz 1–10 review in PR #84. It preserves every original Hindi ayah and clause verbatim and uses the existing reader alignment format. A word may select a complete multiword Hindi expression, several separated spans, or a genuinely shared predicate. No one-to-one token rule is used.

## Evidence and responsibilities

- `phrase-review/`: sequential source-auditor receipts comparing every Arabic word and full ayah against Fateh Muhammad Jalandhari Urdu and the unchanged authored Hindi.
- `tap-review/`: independent mapping-auditor receipts, explicit literal phrase expectations, contextual meaning and note checks.
- `lead-approved-changes.json`: only changes independently reviewed by the lead. `apply_verified_fixes.py` replays them against the recorded main commit and refuses mismatched old text.
- `check_progress.py`: verifies actual receipt continuity, duplicates, complete Hindi preservation, and the absence of source changes outside the requested batch. It does not infer semantic correctness from coverage.
- `source-retrieval-comparison.json`: all 2,058 Jalandhari reference rows match the freshly retrieved primary text. This proves reference identity, not completed semantic review.
- `checkpoints/juz-11/`: historical 352-case snapshot, explicitly provisional.
- `checkpoints/juz-11-complete-predicates/`: 363 independent native literal assertions pass after the two auditors and lead corrected complete Hindi predicate sharing and the 9:117 modality note. This earlier checkpoint is superseded by the broader note-preservation checkpoint below; full Juz 11–20 completion remains open.

- `checkpoints/through-011-045-notes/`: 549 independent literal phrase cases and 899 original-note tap obligations pass in the actual reader after restoring five missing note appearances. This remains a partial-batch checkpoint.

- `checkpoints/through-011-065-notes/`: 639 independent literal phrase cases and 985 original-note tap obligations pass through 11:65. This checkpoint is newer than the through-11:45 run and still does not complete the requested batch.

- `checkpoints/through-011-105-popups/`: 756 exact Hindi phrase cases, 49 independently authored visible popup expectations, and 1,096 original-note tap obligations pass through 11:105. These are targeted regressions inside reviewed coverage; full-batch semantic review and full-word traversal are still pending.

- `checkpoints/through-011-123-popups/`: 821 exact Hindi phrase cases, 79 visible popup expectations and 1,146 original-note tap obligations pass through the end of Hud. The tested code has 314 explicit decisions in 195 ayahs, with source review through 12:20; the next mapping/native checkpoint is still in progress. All 50 Hindi validation tests pass. This is not full-batch acceptance.

- `checkpoints/through-012-020-popups/`: 864 exact phrase, 122 visible popup and 1,202 original-note checks pass on the 348-decision code state. Subsequent narrow contextual-popup addenda remain open; source review extends 12:40 and this checkpoint does not represent final batch acceptance.

- `checkpoints/through-012-040-popups/`: 958 exact phrase, 216 visible popup and 1,286 original-note checks pass on the 353-decision code state through 12:40. Both auditors have closed309 sequential ayahs; the requested full batch remains in progress.

- `checkpoints/through-012-065-popups/`: 1,017 exact phrase, 275 visible popup and 1,363 original-note checks pass on the 378-decision code state through 12:65. Both auditors have closed 334 sequential ayahs / 5,525 body words. The full requested batch remains in progress.

- `checkpoints/through-012-087-popups/`: 1,087 exact phrase, 345 visible popup and 1,459 original-note checks pass on the 410-decision code state through 12:87. Both auditors have closed 356 ayahs / 5,908 words; source review extends through 12:111, whose proposals are not included in this tested checkpoint. Full batch remains in progress.

- `checkpoints/through-012-111-popups/`: 1,172 exact phrase, 430 visible popup and 1,556 original-note checks pass on the 440-decision code state through 12:111. Both auditors have closed 380 ayahs / 6,280 words. Surah 13 source review has begun; full batch remains in progress.

- `checkpoints/through-013-015-popups/`: 1,238 exact phrase, 496 visible popup and 1,628 original-note checks pass on the 468-decision code state through 13:15. Both auditors have closed 395 ayahs / 6,567 words. This remains partial coverage of the requested batch.

The two auditors work separately; the lead cross-checks every proposed correction. Addenda explicitly record subsequently discovered omissions. Native traversal checks the real reader behavior; semantic judgments require the source reviews and independent phrase expectations as well.

## Completion gate

Both auditors must finish every requested ayah and Arabic body word in order. All accepted changes must retain exact Hindi text and correct existing notes. Final corpus validation, meaningful native reader checks and GitHub Android packaging/lint checks must pass before the authorized merge to main.

- `checkpoints/through-014-052-resumed/`: resumed isolated snapshot,571 explicit decisions/348 modified ayahs. Both reviewers close475 sequential ayahs/7,964 body words.1,533 exact native Hindi phrase cases,791 visible popup cases,1,967 original-note obligations and50 Hindi tests pass. All230 captured source/runtime inputs remained unchanged during the run. Actual corrected full relation at14:46 and original-note restorations14:5/26 included. Full requested batch remains in progress.
