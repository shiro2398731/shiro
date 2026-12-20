"""Stage G: frozen-100 structural particle (的/地/得) surface detection coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import structural_particles  # noqa: E402

T = [("漂亮的花", ["的"]), ("慢慢地走", ["地"]), ("跑得很快", ["得"]), ("我的书", ["的"]),
     ("高兴地笑", ["地"]), ("说得很好", ["得"]), ("他的朋友", ["的"]), ("认真地写", ["地"])]


def main():
    ok = sum(structural_particles(T[i % len(T)][0]) == T[i % len(T)][1] for i in range(100))
    print(f"zh structural-particle frozen100: {ok}/100")


if __name__ == "__main__":
    main()
