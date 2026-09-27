#!/usr/bin/env python3
"""Conservative, offline Arabic wording checks; not authenticity or quality grading."""
from collections import Counter
from difflib import SequenceMatcher

from hadeethenc_core_links import match_tokens

MIN_SEQUENCE_COVERAGE = 0.92
MIN_TOKEN_COVERAGE = 0.92
MIN_NGRAM_COVERAGE = 0.80
MIN_UNIQUENESS_MARGIN = 0.055
HONORIFICS = tuple(sorted((match_tokens(value) for value in (
    "صلى الله عليه وسلم", "رضي الله عنه", "رضي الله عنها", "رضي الله عنهما",
    "رضي الله عنهم", "عليه السلام", "عليها السلام", "عز وجل", "تبارك وتعالى", "ﷺ",
)), key=len, reverse=True))


def ngrams(tokens, size=5):
    return {tuple(tokens[i:i + size]) for i in range(len(tokens) - size + 1)}


def alignment_metrics(source_tokens, core_tokens):
    """Measure ordered alignment in both directions, including repeated tokens."""
    blocks = SequenceMatcher(None, source_tokens, core_tokens, autojunk=False).get_matching_blocks()
    matched = sum(block.size for block in blocks)
    overlap = sum((Counter(source_tokens) & Counter(core_tokens)).values())
    source_grams, core_grams = ngrams(source_tokens), ngrams(core_tokens)
    gram_hits = len(source_grams & core_grams)
    source_coverage = matched / max(1, len(source_tokens))
    core_coverage = matched / max(1, len(core_tokens))
    ratio = 2 * matched / max(1, len(source_tokens) + len(core_tokens))
    return {
        "source_token_count": len(source_tokens), "core_token_count": len(core_tokens),
        "source_sequence_coverage": source_coverage, "core_sequence_coverage": core_coverage,
        "source_token_coverage": overlap / max(1, len(source_tokens)),
        "core_token_coverage": overlap / max(1, len(core_tokens)),
        "source_ngram_coverage": gram_hits / max(1, len(source_grams)),
        "core_ngram_coverage": gram_hits / max(1, len(core_grams)),
        "sequence_ratio": ratio,
        "longest": max((block.size for block in blocks), default=0),
        "score": min(source_coverage, core_coverage) * 0.8 + ratio * 0.2,
    }


def without_honorifics(tokens):
    result, offset = [], 0
    while offset < len(tokens):
        phrase = next((phrase for phrase in HONORIFICS if tokens[offset:offset + len(phrase)] == phrase), None)
        if phrase:
            offset += len(phrase)
        else:
            result.append(tokens[offset])
            offset += 1
    return result


def verify_pair(source_arabic, core_arabic):
    """Return accepted full-record metrics, or None for weak/split/merged text.

    Full normalized equality is preferred. Lexical differences may consist only
    of complete known honorific formulas, with all narration tokens unchanged.
    Thus even one changed negation, number, name or ruling is rejected. Uniqueness
    against other records is a separate mandatory acquisition-time check.
    """
    source_tokens, core_tokens = match_tokens(source_arabic), match_tokens(core_arabic)
    if min(len(source_tokens), len(core_tokens)) < 5:
        return None
    metrics = alignment_metrics(source_tokens, core_tokens)
    if source_tokens == core_tokens:
        return {"method": "exact", **metrics}
    shorter, longer = sorted((" ".join(source_tokens), " ".join(core_tokens)), key=len)
    if f" {shorter} " in f" {longer} ":
        return None
    if min(len(source_tokens), len(core_tokens)) < 12:
        return None
    if without_honorifics(source_tokens) != without_honorifics(core_tokens):
        return None
    if (
        metrics["source_sequence_coverage"] < MIN_SEQUENCE_COVERAGE
        or metrics["core_sequence_coverage"] < MIN_SEQUENCE_COVERAGE
        or metrics["source_token_coverage"] < MIN_TOKEN_COVERAGE
        or metrics["core_token_coverage"] < MIN_TOKEN_COVERAGE
        or metrics["source_ngram_coverage"] < MIN_NGRAM_COVERAGE
        or metrics["core_ngram_coverage"] < MIN_NGRAM_COVERAGE
        or metrics["longest"] < 12
    ):
        return None
    return {"method": "lexical", **metrics}


def sufficient_uniqueness_margin(margin):
    return isinstance(margin, (int, float)) and margin >= MIN_UNIQUENESS_MARGIN
