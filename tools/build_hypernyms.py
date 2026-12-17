"""Build Chinese hypernym pairs from Princeton WordNet + COW lemma map.

Inputs (local, not committed):
  data/lexicon/wordnet/wordnet/data.noun
  data/lexicon/cmn/cow/wn-data-cmn.tab
Output:
  data/lexicon/dict_hypernym.txt   child<TAB>parent
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PWN = ROOT / "data/lexicon/wordnet/wordnet/data.noun"
COW = ROOT / "data/lexicon/cmn/cow/wn-data-cmn.tab"
OUT = ROOT / "data/lexicon/dict_hypernym.txt"


def parse_pwn(path: pathlib.Path) -> dict[str, set[str]]:
    parents: dict[str, set[str]] = {}
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line or line[0] == " " or "|" not in line:
            continue
        head = line.split("|", 1)[0].split()
        try:
            offset = head[0]
            wcnt = int(head[3], 16)
            idx = 4 + 2 * wcnt
            pcnt = int(head[idx], 10)
            idx += 1
            synset = f"{offset}-n"
            for _ in range(pcnt):
                symbol, poffset, pos = head[idx], head[idx + 1], head[idx + 2]
                idx += 4
                if pos == "n" and symbol in ("@", "@i"):
                    parents.setdefault(synset, set()).add(f"{poffset}-n")
        except (IndexError, ValueError):
            continue
    return parents


def load_cow(path: pathlib.Path) -> dict[str, set[str]]:
    lemmas: dict[str, set[str]] = {}
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[1] == "cmn:lemma":
            lemmas.setdefault(parts[0], set()).add(parts[2].strip())
    return lemmas


def main() -> None:
    parents = parse_pwn(PWN)
    cow = load_cow(COW)
    pairs = set()
    for child, ps in parents.items():
        for parent in ps:
            for a in cow.get(child, ()):
                for b in cow.get(parent, ()):
                    if len(a) >= 2 and len(b) >= 2 and a != b:
                        pairs.add((a, b))
    OUT.write_text("\n".join(f"{a}\t{b}" for a, b in sorted(pairs)),
                   encoding="utf-8")
    print(f"hypernym_pairs={len(pairs)} source_synsets={len(cow)}")


if __name__ == "__main__":
    main()
