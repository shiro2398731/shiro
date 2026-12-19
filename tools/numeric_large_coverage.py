"""Stage G: large Chinese-number (万/亿/零) rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import cn_to_int  # noqa: E402

DIG = "零一二三四五六七八九"


def cn_big(n: int) -> str:
    # canonical 0..999999999 with 亿/万/千/百/十/零
    if n == 0:
        return "零"
    units = [(100000000, "亿"), (10000, "万"), (1000, "千"), (100, "百"), (10, "十")]
    out = []
    for u, name in units:
        q, n = divmod(n, u)
        if q:
            out.append(cn_big(q) + name if q > 1 or u >= 10000 else name)
            if n:
                out.append("零" if n < u // 10 else "")
        elif out and n and not out[-1].endswith("零"):
            out.append("零")
    if n:
        out.append(DIG[n])
    return "".join(out)


def main():
    rows = []
    for i in range(100):
        n = 1 + (i * 7919) % 99999999
        rows.append((cn_big(n), n))
    ok = sum(cn_to_int(x) == y for x, y in rows)
    print(f"zh large-number frozen100: {ok}/100")


if __name__ == "__main__":
    main()
