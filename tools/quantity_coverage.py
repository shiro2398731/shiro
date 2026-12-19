"""Stage G: frozen-100 quantity-phrase extraction rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import extract_quantities  # noqa: E402

Q = [("三个苹果", "三个"), ("两本书", "两本"), ("五天", "五天"), ("三公里", "三公里"),
     ("一杯水", "一杯"), ("十分钟", "十分钟"), ("两位老师", "两位"), ("六只猫", "六只")]


def main():
    ok = 0
    for i in range(100):
        q, exp = Q[i % len(Q)]
        ok += int(extract_quantities(f"这里有{q}。") == [exp])
    print(f"zh quantity-extraction frozen100: {ok}/100")


if __name__ == "__main__":
    main()
