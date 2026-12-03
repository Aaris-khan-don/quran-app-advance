#!/usr/bin/env python3
"""Convert editor-authored {word} / {first-last} spans to checked alignment JSON.

This is a notation parser, not a translator or word-alignment guesser. Repeated markers
represent split Hindi realizations; a range explicitly records a many-to-many phrase.
"""
from __future__ import annotations
import re

MARKER = re.compile(r'\{(0|[1-9][0-9]*)(?:-([1-9][0-9]*))?\}')
PUNCTUATION = ' \t\n।,;:!?—–…“”‘’"'


def parse_clause(marked, start_word, end_word):
    markers = list(MARKER.finditer(marked))
    if not markers or markers[0].start() != 0:
        raise ValueError('A marked clause must start with a source marker')
    groups = {}
    segments = []
    for i, match in enumerate(markers):
        first = int(match.group(1))
        last = int(match.group(2) or first)
        text = marked[match.end():markers[i + 1].start() if i + 1 < len(markers) else len(marked)]
        if not text or '{' in text or '}' in text:
            raise ValueError('Empty span or malformed marker')
        if first == 0:
            if last != 0:
                raise ValueError('Zero cannot start a source word range')
        else:
            if first < start_word or last > end_word or last < first or not text.strip():
                raise ValueError('Source range outside the clause or linked whitespace')
            if first in groups and groups[first][0] != last:
                raise ValueError('Conflicting definitions for a source group')
            groups.setdefault(first, (last, []))[1].append(text)
        segments.append([first, text])
    links = []
    next_word = start_word
    for first, (last, fragments) in sorted(groups.items()):
        if first != next_word:
            raise ValueError(f'Source words are omitted or overlap at {next_word}')
        gloss = ' '.join(fragment.strip(PUNCTUATION) for fragment in fragments)
        gloss = re.sub(r'\s+', ' ', gloss).strip()
        if not gloss:
            raise ValueError('A source word is linked only to punctuation')
        links.append([first, last, gloss])
        next_word = last + 1
    if next_word != end_word + 1:
        raise ValueError(f'Source words are omitted at {next_word}')
    return {'links': links, 'hindi': segments, 'clauseHindi': ''.join(part[1] for part in segments)}
