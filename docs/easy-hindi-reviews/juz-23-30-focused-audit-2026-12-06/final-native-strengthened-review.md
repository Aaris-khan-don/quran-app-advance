> **Historical pre-integration snapshot.** This review examined the earlier 78-method version. Its subsequently completed full run recorded two failures, preserved in `native/final-reader-verification.json`. The current 82-method result is [here](native/final-reader-attempt-2-verification.json); incoming integration and the independently reviewed legacy-oracle correction are described in [technical-method.md](technical-method.md).

# Independent review of final reader assertions and runner

Status: **READ-ONLY REVIEW COMPLETE — no blocking defect found.** This is a code and existing-evidence review. I did not prepare or execute a harness, change a repository file, or claim that the final 78-method suite has passed.

## Reviewed versions

- Current `ReaderHitTest.java`: `a6688a7bb75f13975d5f6915e1af66c9531893cfc362f88abd68c81841f67306`.
- Previous frozen Juz 29 copy: `d8c9f02ed438cceb9a4670b386f42c857f435c912cd2c205209499a04a467a88`.
- `/tmp/quran-reader-tools/run_frozen_full.py`: `86184d21cb09622ffd6b75a8d613b1c06aae907bbc410ce68d89dfbd46b833e4`.

The narrow test diff contains additions only. All 78 test method names, including their order, are identical to the prior frozen suite. Existing callback, selected-word identity, pin state, popup meaning/note, Hindi selection, and traversal-count assertions remain in place.

## Exact highlighting

The new helper builds the expected set from the canonical code-point start/end of each expected `ContentStore.Word`, converts those offsets to UTF-16 positions, and compares them with the character positions of actually underlined `ClickableSpan`s after `updateDrawState`. Equal Arabic surface strings at different positions therefore cannot satisfy the wrong target. Letters, digits and combining marks are included; whitespace and punctuation are intentionally excluded.

I read `QuranText` construction, `WordSpan.updateDrawState`, `selectAligned`, and `LinkedAyahTranslation.select`. The opening Bismillah replaces one separator space with a newline without changing code-point or UTF-16 length. Its offsets therefore remain compatible with the new helper. Legitimate groups are represented by a list of their individual canonical word intervals, rather than one interval including an intervening standalone pause mark. Forward selection uses the single member when a specific member meaning exists; otherwise it uses the link's members. Reverse selection correctly expects the whole primary link, matching production behavior.

Every reverse Hindi token visited by the existing traversal now also checks the complete ordered list of painted Hindi fragments belonging to its primary link. This is an additional check of actual span draw state. Independent literal fixtures retain their separate exact Hindi character-position checks. These are token-center and span-state assertions, not screenshots or a claim about every pixel.

## Paired control evidence actually inspected

I read both control JSON receipts, parsed both original XML result sets and stack traces, compared the mutated production copy, and independently checked copied sources.

| Existing control | Actual result |
|---|---|
| Reverse-only whole-clause Arabic paint, preserving selected ID/callback/popup | One test, one expected assertion failure, zero errors/skips; 6.561 seconds |
| Unmodified production counterpart | One test, zero failures/errors/skips; 32.779 seconds |

The negative stack reaches `assertArabicUnderlinedWords` from `verifyHindiTouches`; expected positions 2–7 instead receive the rest of the clause as well. Only the copied `LinkedAyahTranslation.java` differs from current production among the 30 production copies. Its test and POM match the repository. The positive harness has all 30 prepared/current/copied production hashes equal, and its test/POM also match. Its XML stdout confirms 357 ayahs, 2,628 body Arabic targets, 12 opening targets and 5,655 Hindi targets per width; all those Hindi targets also pass in the expanded layout at both 360 and 510 px.

Evidence is under `docs/easy-hindi-reviews/juz-23-30-focused-audit-2026-12-06/native/`, in `reverse-paint-{negative,positive}-control.json` and the corresponding logs/XML. This successful single traversal establishes the control, not final whole-Quran success.

## Full-runner review

The runner requires an unused attempt label and a prepared harness with no existing Surefire reports. It captures all 127 distinct runtime/fixture inputs: 114 easy-Hindi JSON files, the Fatiha template, font, two Tanzil source files, and all nine external fixture files used by the suite. It checks the 30 production-source entries against both current repository bytes and executed copies, and checks the test/POM copies. It repeats those checks after execution and also requires the preparer and prepared dependency files to remain unchanged.

The XML gate requires all 78 distinct method names parsed from the current test to appear exactly once, test totals of 78/0/0/0, no failure/error/skipped children, Maven exit zero, and no changed runtime/fixture input. The preserved receipt includes hashes, copied-source proof, command, per-method output and timing, and XML/log evidence. Existing failed attempts cannot silently be reused or overwritten. Post-run freshness failures stop before a PASS can be written.

## Authorized next path, after final semantic/build freeze

Create a genuinely fresh harness with the existing `prepare.py`, current Java/test/POM and pinned local AARs; do not reuse a previously run directory. Then run:

```sh
python3 /tmp/quran-reader-tools/run_frozen_full.py \
  --workdir /tmp/quran-native-final78 \
  --label final-reader
```

Use a fresh directory and unused `final-reader-attempt-N` label if retrying. Keep sources, generated assets, fixtures and test/POM frozen throughout. Final PASS remains pending the actual full run and subsequent CI/build gates.
