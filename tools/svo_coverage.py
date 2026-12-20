"""Stage G: frozen-100 simple SVO role extraction rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import SVO_SUBJECTS, SVO_VERBS, svo_roles  # noqa: E402

OBJECTS = ["苹果", "书", "电视", "作业", "球", "水果", "水", "门", "饭"]


def main():
    ok = 0
    for i in range(100):
        s = SVO_SUBJECTS[i % len(SVO_SUBJECTS)]
        v = SVO_VERBS[(i // len(SVO_SUBJECTS)) % len(SVO_VERBS)]
        o = OBJECTS[(i // 25) % len(OBJECTS)]
        r = svo_roles(f"{s}{v}{o}")
        ok += int(r == {"subject": s, "verb": v, "object": o})
    print(f"zh simple-svo frozen100: {ok}/100")


if __name__ == "__main__":
    main()
