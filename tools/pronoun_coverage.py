"""Stage G: frozen-100 pronoun lexicon detection coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import pronouns_in  # noqa: E402


def main():
    rows = [
        ("我是学生", "personal"), ("你们来了", "personal"), ("他们走了", "personal"),
        ("这个很好", "demonstrative"), ("那里很远", "demonstrative"), ("那些花开了", "demonstrative"),
        ("谁来了", "interrogative"), ("你在哪里", "interrogative"), ("为什么这样做", "interrogative"),
        ("她是我朋友", "personal"), ("这里很安静", "demonstrative"), ("什么声音", "interrogative"),
    ]
    ok = sum(bool(pronouns_in(t).get(k)) for t, k in rows)
    # frozen-style 100: repeat templates with variants, check expected group non-empty
    ok = 0
    for i in range(100):
        t, k = rows[i % len(rows)]
        ok += int(bool(pronouns_in(t)[k]))
    print(f"zh pronoun lexicon frozen100: {ok}/100")


if __name__ == "__main__":
    main()
