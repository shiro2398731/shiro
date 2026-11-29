r"""思想流原型（2026-11-29，只读副本）。

不是 L6 翻译器。先回答：她有没有“思想候选”，以及她能不能只表达
被自己工作空间选中的那个。

候选（都来自 L5 自身）：
- notice(uid)        : workspace 点火
- surprise(pred,got) : 自我模型的预测落空
- move(a,b)          : 实际转移
- unresolved(a,b)    : 最高张力对

选择：**只表达与本次点火同一个 uid 的候选**（工作空间的选择）。
表达决定：该候选的符号键不在她的表达历史里 -> 说；否则沉默。
输出是符号串（不是人话、不是位置报告）。

Run: .\.venv\Scripts\python.exe tools/thought_stream_prototype.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 500
CP = Path("data/state/_thought_proto.pkl")


def sig(t) -> str:
    kind = t[0]
    return ":".join([kind] + [str(x) for x in t[1:]])


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    prev_ign = int(st.workspace.total_ignitions)
    expressed: set[str] = set()
    rows = []
    for _ in range(STEPS):
        cur = st.detector.current_attractor
        pred = st.self_model.predict(int(cur)) if cur is not None else None
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        nxt = st.detector.current_attractor
        ign_delta = int(st.workspace.total_ignitions) - prev_ign
        prev_ign = int(st.workspace.total_ignitions)
        ign_uid = None
        if ign_delta and st.workspace.history:
            ign_uid = int(st.workspace.history[-1].attractor_id)

        candidates = []
        if ign_uid is not None:
            candidates.append(("notice", ign_uid))
        if cur is not None and nxt is not None and int(cur) != int(nxt):
            candidates.append(("move", int(cur), int(nxt)))
        if pred is not None and nxt is not None and int(pred) != int(nxt):
            candidates.append(("surprise", int(pred), int(nxt)))
        ts = st.drive.last
        if ts:
            top = max(ts, key=lambda t: t.amount)
            candidates.append(("unresolved", int(top.a), int(top.b)))

        # 她自己的工作空间选了谁：本次点火的 uid
        chosen = None
        for c in candidates:
            if ign_uid is not None and any(x == ign_uid for x in c[1:]):
                chosen = c
                break
        spoke = None
        if chosen is not None:
            key = sig(chosen)
            if key not in expressed:
                expressed.add(key)
                spoke = key
        rows.append({
            "cur": cur, "next": nxt, "ign": ign_uid,
            "candidates": [sig(c) for c in candidates],
            "chosen": None if chosen is None else sig(chosen),
            "spoke": spoke,
        })
    CP.unlink(missing_ok=True)

    all_keys = [sig(c) for r in rows for c in r["candidates"]]
    out = {
        "steps": STEPS,
        "ignitions": sum(1 for r in rows if r["ign"] is not None),
        "distinct_candidates": len(set(all_keys)),
        "distinct_spoken": len(expressed),
        "spoken": sorted(expressed),
        "silent_steps": sum(1 for r in rows if r["spoke"] is None),
        "sample": rows[:3],
    }
    dest = Path("data/exp/thought_stream_prototype.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"summary": out, "rows": rows},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("== 思想流原型（副本 %d 步）==" % STEPS)
    for k, v in out.items():
        if k != "sample":
            print(f"  {k}: {v}")
    print("  样本:")
    for r in rows[:3]:
        print("   ", r)
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
