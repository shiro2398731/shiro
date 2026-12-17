"""Context word-sense selection using COW synsets.

Each word may belong to several Chinese Open WordNet synsets. The context
votes by overlapping with the other lemmas in each synset; longest matches
score higher. No LLM, no hand-written sense labels.
"""
from __future__ import annotations

import collections
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
COW = ROOT / "data/lexicon/cmn/cow/wn-data-cmn.tab"


def load_inventory() -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    by_word: dict[str, list[str]] = collections.defaultdict(list)
    by_synset: dict[str, list[str]] = collections.defaultdict(list)
    if not COW.exists():
        return {}, {}
    for line in COW.read_text(
            encoding="utf-8", errors="ignore").splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[1] == "cmn:lemma":
            by_word[parts[2]].append(parts[0])
            by_synset[parts[0]].append(parts[2])
    return dict(by_word), dict(by_synset)


_BY_WORD, _BY_SYNSET = load_inventory()


def _lcs_len(a: str, b: str) -> int:
    best = 0
    dp = [0] * (len(b) + 1)
    for ca in a:
        prev = 0
        for j, cb in enumerate(b, 1):
            old = dp[j]
            dp[j] = prev + 1 if ca == cb else 0
            prev = old
            best = max(best, dp[j])
    return best


def resolve(word: str, context: str) -> tuple[str | None, float, list[str]]:
    word = str(word or "")
    context = str(context or "")
    # A numeral immediately before the target is a strong clue for a
    # numeral/measure-word sense (e.g. 一打 = a dozen).
    numeral_context = bool(re.search(
        r"[一二三四五六七八九十百千万亿两]" + re.escape(word), context))
    best_synset = None
    best_score = 0.0
    best_lemmas: list[str] = []
    best_specificity = 0
    best_numeral = False
    num_re = re.compile(r"^[一二三四五六七八九十百千万亿两]+$")
    # Do not let the target word itself vote for its own sense.
    match_context = context.replace(word, "") if word else context
    for synset in _BY_WORD.get(word, ()):
        is_numeral_sense = any(
            num_re.match(x or "") for x in _BY_SYNSET.get(synset, ()))
        others = []
        score = 0
        for x in _BY_SYNSET.get(synset, ()):
            if x == word:
                continue
            overlap = _lcs_len(match_context, x)
            if overlap > 0:
                others.append(x)
                score = max(score, overlap)
        synset_lemmas = _BY_SYNSET.get(synset, ())
        numeral_match = numeral_context and is_numeral_sense
        if (numeral_match and not best_numeral) or (
                numeral_match == best_numeral and (
                    score > best_score or (
                        score == best_score and score > 0
                        and len(synset_lemmas) < best_specificity))):
            best_synset, best_score, best_lemmas = synset, float(score), others
            best_specificity = len(synset_lemmas)
            best_numeral = bool(numeral_match)
    return best_synset, best_score, best_lemmas


def candidates(word: str) -> list[str]:
    return list(_BY_WORD.get(str(word or ""), ()))
