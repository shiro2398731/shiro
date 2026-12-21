"""Short-fragment loop detector / output gate (S2-56; integrated live 2026-12-21).

Originally candidate-only research; authorized maintenance on 2026-12-21 wired
it into DialogueMemory.spoke and process_2_mind._submit_candidate output gates.
Pure functions + no LLM.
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


_NORM_RE = re.compile(r"[\s/／|、,，;；。.!！?？~～…·\"'“”‘’]+")


def normalize_reply(text: str) -> str:
    return _NORM_RE.sub("", str(text or "").strip()).lower()


def cross_turn_repeat_score(text: str, recent_texts, window: int = 10,
                            min_repeats: int = 4, min_len: int = 4,
                            max_distinct: int = 3) -> dict:
    """Candidate-only cross-turn repetition check. Counts how many of the last
    `window` prior texts normalize equal to the candidate (including the new
    candidate as one occurrence). Flags only if normalized length >= min_len,
    repeats >= min_repeats and ratio >= .4. Toy/research; not wired live."""
    norm = normalize_reply(text)
    hist = list(recent_texts)[-max(1, int(window)):]
    same = sum(1 for h in hist if normalize_reply(h) == norm) if norm else 0
    count = same + 1
    ratio = count / float(len(hist) + 1) if hist else 0.0
    norms = [normalize_reply(h) for h in hist if normalize_reply(h)]
    if norm:
        norms.append(norm)
    distinct = len(set(norms))
    flagged = (bool(norm) and len(norm) >= int(min_len) and count >= int(min_repeats)
               and ratio >= 0.4 and distinct <= int(max_distinct))
    return {"flagged": flagged, "normalized": norm, "normalized_len": len(norm),
            "same_in_recent": same, "count_with_candidate": count,
            "window_used": len(hist), "ratio": ratio,
            "distinct_in_window": distinct, "max_distinct": int(max_distinct)}


def combined_repeat_score(text: str, recent_texts=None) -> dict:
    internal = short_fragment_loop_score(text)
    cross = cross_turn_repeat_score(text, recent_texts or [])
    return {"flagged": bool(internal["flagged"] or cross["flagged"]),
            "internal_flagged": bool(internal["flagged"]),
            "cross_turn_flagged": bool(cross["flagged"]),
            "internal_score": internal["score"], "internal_reasons": internal["reasons"],
            "cross_turn": cross}


def should_hold_reply(text: str, recent_texts=None) -> dict:
    """Candidate-only output gate (NOT wired into DialogueMemory.spoke/P2).
    Combines existing long-repetition guard (read-only import) with short-loop
    and cross-turn candidates. Returns hold + all component flags for audit."""
    from .framework.dialogue import is_repetitive_text
    legacy = bool(is_repetitive_text(text))
    comb = combined_repeat_score(text, recent_texts or [])
    hold = bool(legacy or comb["flagged"])
    reasons = []
    if legacy:
        reasons.append("legacy_long_repetition")
    if comb["internal_flagged"]:
        reasons.extend(comb["internal_reasons"] or ["internal_short_loop"])
    if comb["cross_turn_flagged"]:
        reasons.append("cross_turn_repeat")
    return {"hold": hold, "candidate_only": True, "legacy_long": legacy,
            "internal_flagged": comb["internal_flagged"],
            "cross_turn_flagged": comb["cross_turn_flagged"],
            "reasons": sorted(set(reasons)), "internal_score": comb["internal_score"],
            "cross_turn": comb["cross_turn"]}
