"""Stage G: frozen-100 regex contact extraction coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import extract_contacts  # noqa: E402


def main():
    ok = 0
    for i in range(100):
        email = f"user{i}@example.com"
        url = f"https://example.com/a{i}"
        phone = f"138{i:08d}"
        text = f"联系邮箱{email}，网址{url}，手机{phone}。"
        s = extract_contacts(text)
        ok += int(s["emails"] == [email] and s["urls"] == [url] and s["phones"] == [phone])
    print(f"zh contact-extraction frozen100: {ok}/100")


if __name__ == "__main__":
    main()
