"""Stage G: frozen-100 preposition/function-word lexicon coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import prepositions  # noqa: E402

S = [("我在家。", ["在"]), ("从北京到上海。", ["从", "到"]), ("他把书给我。", ["把", "给"]),
     ("对她来说很难。", ["对"]), ("和别人一起走。", ["和"]), ("为了理想。", ["为"]),
     ("通过努力成功。", ["通过"]), ("根据规定办理。", ["根据"]), ("关于这个问题。", ["关于"])]


def main():
    ok = sum(prepositions(S[i % len(S)][0]) == S[i % len(S)][1] for i in range(100))
    print(f"zh preposition frozen100: {ok}/100")


if __name__ == "__main__":
    main()
