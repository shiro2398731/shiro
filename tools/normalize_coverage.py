"""Stage G: frozen-100 text normalization rule coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import normalize_text  # noqa: E402


def main():
    ok = 0
    for i in range(100):
        ascii_text = f"ID{i:04d}  Price={i * 3}  OK"
        full = "".join(chr(ord(c) + 0xFEE0) if 0x21 <= ord(c) <= 0x7E else c for c in ascii_text)
        raw = "  " + full + "\u3000  "
        expected = " ".join(ascii_text.split())
        ok += int(normalize_text(raw) == expected)
    print(f"zh normalize-text frozen100: {ok}/100")


if __name__ == "__main__":
    main()
