"""Internal Chinese number/date normalization rules (self-contained, no LLM/encoder)."""
from __future__ import annotations

import re

DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9}
UNITS = {"十": 10, "百": 100, "千": 1000}
BIG = {"万": 10000, "亿": 100000000}


def cn_to_int(s: str) -> int:
    s = s.strip().replace(" ", "")
    if not s:
        raise ValueError("empty")
    if all(ch in DIGITS for ch in s):  # digit-by-digit years like 二〇二六
        return int("".join(str(DIGITS[ch]) for ch in s))
    total = section = number = 0
    for ch in s:
        if ch in DIGITS:
            number = DIGITS[ch]
        elif ch in UNITS:
            if number == 0:
                number = 1
            section += number * UNITS[ch]
            number = 0
        elif ch in BIG:
            section = (section + number) * BIG[ch]
            total += section
            section = 0
            number = 0
        else:
            raise ValueError(f"bad numeral: {s}")
    return total + section + number


DATE_RE = re.compile(r"([零〇一二两三四五六七八九十]{4})年([零〇一二两三四五六七八九十]{1,3})月([零〇一二两三四五六七八九十]{1,3})日")


def normalize_date(text: str) -> str | None:
    m = DATE_RE.search(text)
    if not m:
        return None
    y, mo, d = (cn_to_int(x) for x in m.groups())
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return None
    return f"{y:04d}-{mo:02d}-{d:02d}"


def normalize_number(text: str) -> int | None:
    try:
        return cn_to_int(text)
    except ValueError:
        return None


NEGATIONS = ("不", "没", "未", "别", "无", "勿", "莫")


def relative_date(text: str, base):
    """Resolve common relative dates; base is datetime.date; return ISO or None."""
    import datetime
    t = text.strip()
    fixed = {"今天": 0, "明天": 1, "昨天": -1, "后天": 2, "前天": -2, "大后天": 3}
    if t in fixed:
        d = base + datetime.timedelta(days=fixed[t])
        return d.isoformat()
    m = re.fullmatch(r"([零〇一二两三四五六七八九十百]+)天(后|前)", t)
    if m:
        n = cn_to_int(m.group(1))
        if m.group(2) == "前":
            n = -n
        return (base + datetime.timedelta(days=n)).isoformat()
    return None


def negation_count(text: str) -> int:
    return sum(str(text).count(n) for n in NEGATIONS)


def compare_taller(text: str):
    """Return ('A'/'B'/'same', relation) for simple Chinese comparison templates."""
    t = str(text).strip().rstrip("。")
    for pat, rel in (
        (r"(.+?)比(.+?)矮", "B_taller"),
        (r"(.+?)不如(.+?)高", "B_taller"),
        (r"(.+?)没有(.+?)高", "B_taller"),
        (r"(.+?)比(.+?)高", "A_taller"),
        (r"(.+?)和(.+?)一样高", "same"),
    ):
        m = re.fullmatch(pat, t)
        if m:
            a, b = m.group(1), m.group(2)
            if rel == "A_taller":
                return (a, rel)
            if rel == "B_taller":
                return (b, rel)
            return ("same", rel)
    return None
