"""Candidate-only short-fragment loop detector research (S2-56).

NOT imported by live P2 / DialogueMemory / spoke(). Pure functions + no LLM.
Motivation (read-only archive forensics): existing is_repetitive_text only
catches long repetitive strings (len >= 80), while archived short fragment
stacks like "你感 / 小灯在吗 / 你感" or "今天 / 今天 / 今天" are 14-42 chars.
"""
from __future__ import annotations

import collections
import re

_SEP_RE = re.compile(r"\s*[/／|\n\r、,，;；]+\s*")
_LAUGH_UNITS = {"哈", "呵", "嘿", "嘻", "哇", "啊", "哦", "嗯"}


def segment_stats(text: str) -> dict:
    t = str(text or "").strip()
    parts = [p.strip() for p in _SEP_RE.split(t) if p and p.strip()]
    n = len(parts)
    counts = collections.Counter(parts)
    top = counts.most_common(1)[0] if counts else ("", 0)
    repeated_segments = sum(c for c in counts.values() if c >= 2)
    return {
        "text_len": len(t), "segments": parts, "n_segments": n,
        "unique_segments": len(counts),
        "unique_ratio": (len(counts) / n) if n else 0.0,
        "top_segment": top[0], "top_count": top[1],
        "top_ratio": (top[1] / n) if n else 0.0,
        "repeated_segment_ratio": (repeated_segments / n) if n else 0.0,
    }


def short_fragment_loop_score(text: str) -> dict:
    """Heuristic candidate: needs at least 3 separated segments and either a
    dominant repeated segment (top_ratio >= .6) or >=60% of segments repeated.
    Also flags a single short unit repeated >=3 times when length >=6, except
    laughter/interjection units. Returns score + reasons; not a clinical truth."""
    t = str(text or "").strip()
    st = segment_stats(t)
    reasons = []
    flagged = False
    n = st["n_segments"]
    if n >= 3:
        if st["top_count"] >= 2 and st["top_ratio"] >= 0.6:
            flagged = True; reasons.append("dominant_repeated_segment")
        if (st["repeated_segment_ratio"] >= 0.6 and st["top_count"] >= 2
                and st["unique_ratio"] <= 0.65):
            flagged = True; reasons.append("many_repeated_segments")
    # compact repetition without separators: e.g. 哈哈哈哈 would be normal laughter;
    # exclude interjection units; only if a non-laughter unit repeats >=3 times.
    if not flagged and n <= 1 and len(t) >= 6:
        m = re.fullmatch(r"(.{1,4}?)\1{2,}", t)
        if m:
            unit = m.group(1)
            if unit not in _LAUGH_UNITS and any(ch not in _LAUGH_UNITS for ch in unit):
                flagged = True; reasons.append("compact_unit_repetition")
    score = 0.0
    if n >= 3:
        score = max(st["top_ratio"], st["repeated_segment_ratio"])
    if flagged and not reasons:
        reasons.append("heuristic")
    return {"flagged": bool(flagged), "score": float(score), "reasons": reasons, **st}


def is_short_fragment_loop(text: str) -> bool:
    return bool(short_fragment_loop_score(text)["flagged"])
