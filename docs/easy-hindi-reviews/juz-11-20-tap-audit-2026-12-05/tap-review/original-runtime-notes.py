#!/usr/bin/env python3
"""Read unchanged baseline notes exactly as the production popup resolves them.

Usage: python3 original-runtime-notes.py SURAH FIRST_AYAH LAST_AYAH
Read-only; the fixed baseline is the completed Juz 1–10 main commit.
This is a visibility inventory, not a semantic-review substitute.
"""
import json
import subprocess
import sys
from pathlib import Path

BASELINE = "9d4d14ec4e645fd2a61eac58c441443a153f8c07"
ROOT = Path(__file__).resolve().parents[4]


def baseline_json(path):
    return json.loads(subprocess.check_output(
        ["git", "show", f"{BASELINE}:{path}"], cwd=ROOT, text=True))


def resolved_note(clause, link, position):
    result = link[3] or clause.get("note", "")
    context = link[2]
    base = link[4] if link[0] == link[1] else ""
    specific = clause.get("wordMeanings", {}).get(str(position))
    if specific:
        note = specific.get("teacherNote", "")
        if note and note != result:
            result = note if result in note else note + "\n" + result
        meaning = specific.get("contextMeaning", "")
        if meaning and meaning != context:
            context = meaning
            result = "इस शब्द का संदर्भ में अर्थ है " + context + "।\n" + result
        base = specific.get("baseMeaning", "")
    if base and base != context:
        result = "आम अर्थ: " + base + "\n" + result
    return result


if __name__ == "__main__":
    surah, first, last = map(int, sys.argv[1:4])
    verses = baseline_json(f"app/src/main/assets/easy-hindi/{surah:03}.json")["verses"]
    for ayah in range(first, last + 1):
        row = verses[str(ayah)]
        print(f"### {surah}:{ayah}")
        for clause in row["clauses"]:
            for link in clause["links"]:
                for position in range(link[0], link[1] + 1):
                    print(json.dumps({"position": position,
                                      "originalLinkRange": link[:2],
                                      "originalGloss": link[2],
                                      "resolvedOriginalNote": resolved_note(clause, link, position)},
                                     ensure_ascii=False))
