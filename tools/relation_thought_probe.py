r"""关系思想工作空间原型（2026-11-29，只读副本）。

不是 L6。先验证：当她的事件变成“关系候选”后，她自己的工作空间能不能
选出一个思想，并且只表达没表达过的那个。

候选（复合，不是单一分数）：
- notice(uid, strength)         工作空间点火
- surprise(pred, got)           自我预测落空
- move(a, b, relation_novelty)  转移（按这条关系是否新）
- unresolved(a, b, amount)      最高张力对

选择：每类候选按**自己这一类**的历史做分位；并列时取最近出现的。
      没人超过自己类的 0.9 分位就沉默——不是外部阈值，是她自己的历史。
表达：被选中的思想 key 不在表达历史里 -> 输出符号；否则沉默。

Run: .\.venv\Scripts\python.exe tools/relation_thought_probe.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 800
CP = Path("data/state/_rel_thought.pkl")


@dataclass
class Thought:
    kind: str
    content: tuple
    born: int
    activation: float = 1.0
    last: int = 0

    @property
    def key(self) -> str:
        return self.kind + ":" + ":".join(str(x) for x in self.content)


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    prev_ign = int(st.workspace.total_ignitions)
    hist: dict[str, deque] = defaultdict(lambda: deque(maxlen=128))
    seen_rel = Counter()
    pool: dict[str, Thought] = {}
    expressed: set[str] = set()
    rows = []
    for step in range(STEPS):
        cur = st.detector.current_attractor
        pred = st.self_model.predict(int(cur)) if cur is not None else None
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        nxt = st.detector.current_attractor
        delta = int(st.workspace.total_ignitions) - prev_ign
        prev_ign = int(st.workspace.total_ignitions)
        ign = None
        if delta and st.workspace.history:
            ign = st.workspace.history[-1]

        cands: list[Thought] = []
        if ign is not None:
            cands.append(Thought("notice", (int(ign.attractor_id),), step,
                                 float(ign.strength)))
        if cur is not None and nxt is not None and int(cur) != int(nxt):
            rel = (int(cur), int(nxt))
            novelty = 1.0 / (1.0 + seen_rel[rel])
            seen_rel[rel] += 1
            cands.append(Thought("move", rel, step, novelty))
        if pred is not None and nxt is not None and int(pred) != int(nxt):
            cands.append(Thought("surprise", (int(pred), int(nxt)), step, 1.0))
        ts = st.drive.last
        if ts:
            top = max(ts, key=lambda t: t.amount)
            cands.append(Thought("unresolved", (int(top.a), int(top.b)), step,
                                 float(top.amount)))

        # activate / refresh pool
        for c in cands:
            hist[c.kind].append(c.activation)
            c.last = step
            c.activation = 1.0
            pool[c.key] = c
        for k in list(pool):
            pool[k].activation *= 0.85
            if step - pool[k].last > 24 or pool[k].activation < 0.05:
                pool.pop(k, None)

        chosen = None
        best = -1.0
        for c in pool.values():
            h = list(hist[c.kind])
            if len(h) < 8:
                continue
            pct = sum(1 for v in h if v <= c.activation) / len(h)
            if pct > best:
                best = pct
                chosen = c
        spoke = None
        if chosen is not None and best >= 0.9 and chosen.key not in expressed:
            expressed.add(chosen.key)
            spoke = chosen.key
        rows.append({
            "step": step, "ign": None if ign is None else int(ign.attractor_id),
            "candidates": [c.key for c in cands],
            "pool": len(pool), "chosen": None if chosen is None else chosen.key,
            "pct": round(best, 3), "spoke": spoke,
        })
    CP.unlink(missing_ok=True)

    kinds = Counter(k.split(":", 1)[0] for k in expressed)
    out = {
        "steps": STEPS,
        "distinct_candidates": len({c for r in rows for c in r["candidates"]}),
        "spoken": len(expressed),
        "spoken_kinds": dict(kinds),
        "silent_steps": sum(1 for r in rows if r["spoke"] is None),
        "sample": rows[:3],
    }
    dest = Path("data/exp/relation_thought_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"summary": out, "spoken": sorted(expressed),
                               "rows": rows}, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 关系思想工作空间原型（副本 %d 步）==" % STEPS)
    for k, v in out.items():
        if k != "sample":
            print(f"  {k}: {v}")
    print("  spoken:", sorted(expressed)[:10])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
