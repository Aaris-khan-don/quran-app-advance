#!/usr/bin/env python3
"""Expose existing sentence pauses without guessing word links or recitation waqf.

An editor may keep several sentences in one source clause to preserve Hindi order.
Split only at an already-written sentence ending, and only when both sides retain
complete, disjoint, consecutive Arabic groups. A reordered/shared group prevents
the split. The joined paragraph must remain byte-for-byte identical.
"""
from __future__ import annotations
from collections import Counter
import copy
import re

CONNECTORS = ('और अगर', 'और जब', 'फिर अगर', 'फिर जब', 'तो अगर', 'भले ही',
              'यहाँ तक कि', 'जब तक', 'और', 'लेकिन', 'क्योंकि', 'ताकि',
              'इसलिए', 'बल्कि', 'अगर', 'जब', 'तो', 'फिर', 'या', 'इसी तरह')
ENDING = re.compile(r'[।!?;][”’\"\']*\s*$')


def connector(text):
    line = text.lstrip('“\"')
    return next((c for c in CONNECTORS if line == c or
                 line.startswith(c + ' ') or line.startswith(c + ',')), None)


def split_clause(clause):
    parts = clause['hindi']
    links = {link[0]: link for link in clause['links']}
    def owners(part):
        return ([part[0]] + (part[2] if len(part) == 3 else [])) if part[0] else []
    remaining = Counter(owner for part in parts for owner in owners(part))
    seen = set()
    cuts = []
    next_source = clause['startWord']
    for index, part in enumerate(parts):
        fragment = part[1]
        for owner in owners(part):
            remaining[owner] -= 1
            seen.add(owner)
        if index == len(parts)-1 or not ENDING.search(fragment):
            continue
        if not seen or any(remaining[group] for group in seen):
            continue
        end = next_source
        for group in sorted(seen):
            if group != end:
                break
            end = links[group][1] + 1
        else:
            cuts.append((index + 1, next_source, end - 1))
            next_source = end
            seen.clear()
    if not cuts:
        return [clause]
    cuts.append((len(parts), next_source, clause['endWord']))
    result = []
    begin = 0
    for stop, first, last in cuts:
        if first > last:
            return [clause]
        spans = copy.deepcopy(parts[begin:stop])
        while spans and not spans[0][1].strip():
            spans.pop(0)
        while spans and not spans[-1][1].strip():
            spans.pop()
        if not spans:
            return [clause]
        spans[0][1] = spans[0][1].lstrip()
        spans[-1][1] = spans[-1][1].rstrip()
        text = ''.join(part[1] for part in spans)
        piece = copy.deepcopy(clause)
        piece.update(startWord=first, endWord=last, clauseHindi=text,
                     hindi=spans, connector=connector(text),
                     links=[copy.deepcopy(link) for link in clause['links']
                            if first <= link[0] <= last])
        result.append(piece)
        begin = stop
    if ' '.join(piece['clauseHindi'] for piece in result) != clause['clauseHindi']:
        return [clause]
    return result


def refine(row):
    row['clauses'] = [piece for clause in row['clauses'] for piece in split_clause(clause)]
    return row
