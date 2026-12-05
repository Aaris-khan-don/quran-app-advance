# Aaris Hindi tap and contextual meaning audit — Juz 11–20

**Status: in progress. Not merged.** The requested batch is 9:93–29:45: 2,058 ayahs, 26,143 canonical Arabic body words, plus 80 opening Bismillah words.

This work starts from main commit `9d4d14ec4e645fd2a61eac58c441443a153f8c07`, after the completed Juz 1–10 review in PR #84. It preserves every original Hindi ayah and clause verbatim and uses the existing reader alignment format. A word may select a complete multiword Hindi expression, several separated spans, or a genuinely shared predicate. No one-to-one token rule is used.

## Evidence and responsibilities

- `phrase-review/`: sequential source-auditor receipts comparing every Arabic word and full ayah against Fateh Muhammad Jalandhari Urdu and the unchanged authored Hindi.
- `tap-review/`: independent mapping-auditor receipts, explicit literal phrase expectations, contextual meaning and note checks.
- `lead-approved-changes.json`: only changes independently reviewed by the lead. `apply_verified_fixes.py` replays them against the recorded main commit and refuses mismatched old text.
- `check_progress.py`: verifies actual receipt continuity, duplicates, complete Hindi preservation, and the absence of source changes outside the requested batch. It does not infer semantic correctness from coverage.
- `source-retrieval-comparison.json`: all 2,058 Jalandhari reference rows match the freshly retrieved primary text. This proves reference identity, not completed semantic review.
- `checkpoints/juz-11/`: first sequential source/mapping review checkpoint, with 352 independent native literal assertions passing. A subsequent complete-predicate review is recorded in addenda and must update these fixtures before final acceptance. Full Juz 11–20 work remains open.

The two auditors work separately; the lead cross-checks every proposed correction. Addenda explicitly record subsequently discovered omissions. Native traversal checks the real reader behavior; semantic judgments require the source reviews and independent phrase expectations as well.

## Completion gate

Both auditors must finish every requested ayah and Arabic body word in order. All accepted changes must retain exact Hindi text and correct existing notes. Final corpus validation, meaningful native reader checks and GitHub Android packaging/lint checks must pass before the authorized merge to main.
