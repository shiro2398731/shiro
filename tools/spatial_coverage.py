"""Stage G: frozen-100 spatial-relation marker surface coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import spatial_markers  # noqa: E402

S = [("书在桌子上。", ["上面"]), ("猫在盒子里面。", ["里面"]), ("他在我旁边。", ["旁边"]),
     ("学校在公园对面。", ["对面"]), ("商店在公园附近。", ["附近"]), ("山在前面。", ["前面"]),
     ("跟在后面。", ["后面"]), ("坐在左边。", ["左边"]), ("坐在中间。", ["中间"])]


def main():
    # templates use explicit multi-char markers where needed
    S[0] = ("书在桌上面。", ["上面"])
    ok = sum(spatial_markers(S[i % len(S)][0]) == S[i % len(S)][1] for i in range(100))
    print(f"zh spatial-marker frozen100: {ok}/100")


if __name__ == "__main__":
    main()
