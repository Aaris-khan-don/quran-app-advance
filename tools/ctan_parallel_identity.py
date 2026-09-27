"""Exact, network-free identity for explicitly attributed parallel narrations.

This proves only that the final named narrator and the complete following Arabic
wording agree. It does not prove equality of the outer chains or transfer grades.
Never label this evidence as a translation of the target collection's edition.
"""
from __future__ import annotations

from hadeethenc_core_links import match_tokens

NORMALIZATION_VERSION = 1
MIN_PROPHETIC_TOKENS = 12

# These are presentation formulae. The full originals are retained in the vault.
HONORIFICS = tuple(tuple(match_tokens(value)) for value in (
    "صلى الله عليه وسلم", "رضي الله عنهما", "رضي الله عنها",
    "رضي الله عنه", "عليه الصلاة والسلام",
))
UNNAMED_ANCHORS = frozenset((
    "ابيه", "جده", "امه", "رجل", "امراه", "النبي", "رسول",
))
# In an introduction such as "I asked Ibn Abbas about Witr", the later عن means
# "about", not a narrator link. Anchor before the opening action so that the
# complete introduction is retained and compared as well.
NARRATIVE_OPENERS = frozenset((
    "سال", "سالت", "وسالت", "فسالت", "كنت", "كنا", "رايت", "راي",
    "خرج", "خرجت", "دخل", "دخلت", "جاء", "ذهب", "قام", "مات", "توفي",
    "فقلت", "قلت", "يوم", "عنده", "عند", "معه",
))


def parallel_narration_tokens(arabic: str) -> list[str] | None:
    """Keep the named narrator plus *all* wording after the first Prophet mention.

    A last-speech-marker heuristic can discard a story's introduction or match a
    different narrator. Here the first mention is found before choosing a prior
    named ``عن`` anchor. No suffix truncation or approximate comparison is used.
    """
    tokens = match_tokens(arabic)
    for phrase in HONORIFICS:
        position = 0
        while position <= len(tokens) - len(phrase):
            if tuple(tokens[position:position + len(phrase)]) == phrase:
                del tokens[position:position + len(phrase)]
            else:
                position += 1
    first = next((position for position in range(len(tokens))
                  if tokens[position:position + 2] == ["رسول", "الله"]
                  or tokens[position] == "النبي"), None)
    if first is None or len(tokens[first:]) < MIN_PROPHETIC_TOKENS:
        return None
    boundary = next((position for position in range(first)
                     if tokens[position] in NARRATIVE_OPENERS), first)
    anchors = [position for position in range(boundary) if tokens[position] == "عن"]
    if not anchors:
        return None
    start = anchors[-1]
    if first - start < 3 or tokens[start + 1] in UNNAMED_ANCHORS:
        return None
    return tokens[start:]


def parallel_narration_identity(arabic: str) -> str | None:
    tokens = parallel_narration_tokens(arabic)
    return " ".join(tokens) if tokens else None
