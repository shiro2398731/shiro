"""External non-LLM Chinese lexical resource adapter.

Reads local copies under data/lexicon/ (not committed):
  dict_synonym.txt   groups: CODE= word word ...
  dict_antonym.txt   pairs:  A——B
  dict_negative.txt  negative words with numeric tags

The resource is used only as a lexical prior. It does not perform reasoning.
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
LEXICON_DIR = ROOT / "data" / "lexicon"
VERSION = "chinese_dictionary@master + PWN3.0 + COW(2014)"
SOURCES = {
    "synonyms": "https://github.com/guotong1988/chinese_dictionary",
    "hypernyms": "https://github.com/nltk/nltk_data wordnet + COW cmn.zip",
}


def _read_lines(name: str) -> list[str]:
    path = LEXICON_DIR / name
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(
        encoding="utf-8", errors="ignore").splitlines() if line.strip()]


def load_groups() -> list[list[str]]:
    groups = []
    for line in _read_lines("dict_synonym.txt"):
        if "=" not in line:
            continue
        words = line.split("=", 1)[1].split()
        if len(words) >= 2:
            groups.append(words)
    return groups


def load_antonyms() -> list[tuple[str, str]]:
    pairs = []
    for line in _read_lines("dict_antonym.txt"):
        if "——" in line:
            a, b = line.split("——", 1)
            if a.strip() and b.strip():
                pairs.append((a.strip(), b.strip()))
    return pairs


def load_negative_words() -> set[str]:
    words = set()
    for line in _read_lines("dict_negative.txt"):
        word = line.split("\t", 1)[0].strip()
        if word:
            words.add(word)
    return words


def load_hypernyms() -> list[tuple[str, str]]:
    pairs = []
    for line in _read_lines("dict_hypernym.txt"):
        if "\t" in line:
            child, parent = line.split("\t", 1)
            if child.strip() and parent.strip():
                pairs.append((child.strip(), parent.strip()))
    return pairs


_CACHE: dict | None = None


def _cache() -> dict:
    global _CACHE
    if _CACHE is None:
        _CACHE = {
            "groups": load_groups(),
            "antonyms": load_antonyms(),
            "negative": load_negative_words(),
            "hypernyms": load_hypernyms(),
        }
    return _CACHE


def _present_terms(text: str, terms) -> set[str]:
    value = str(text or "")
    return {t for t in terms if t and t in value}


def evidence(a: str, b: str):
    """Return (group, score) for the most specific shared sense group."""
    data = _cache()
    best = None
    best_score = -1
    for group in data["groups"]:
        multi = [w for w in group if len(w) >= 2]
        single = [w for w in group if len(w) == 1
                  and any(w in m for m in multi)]
        words = multi + single
        left = _present_terms(a, words)
        right = _present_terms(b, words)
        lo, ro = left - right, right - left
        if not (lo and ro):
            continue
        score = max(len(x) for x in lo) + max(len(x) for x in ro)
        if score > best_score:
            best, best_score = group, score
    return (best, best_score) if best is not None else None


def related(a: str, b: str) -> bool:
    return evidence(a, b) is not None


def antonyms() -> list[tuple[str, str]]:
    return list(_cache()["antonyms"])


def negative_words() -> set[str]:
    return set(_cache()["negative"])


def hypernyms() -> list[tuple[str, str]]:
    return list(_cache()["hypernyms"])


def stats() -> dict:
    data = _cache()
    return {
        "synonym_groups": len(data["groups"]),
        "antonym_pairs": len(data["antonyms"]),
        "negative_words": len(data["negative"]),
        "hypernym_pairs": len(data["hypernyms"]),
        "version": VERSION,
        "sources": SOURCES,
    }
