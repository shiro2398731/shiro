r"""coalition 接真实 L5 状态（副本，2026-12-02）。

每个 step 建节点：
- 当前区域 + 自我模型预测区域（共享 tag=place）
- 当前最高张力对（tag=body）
- 成长压力（tag=growth）
- 新听到的话（tag=heard）

看竞争广播的是一束内容还是单个节点；不接 L6、不改真机。

Run: .\.venv\Scripts\python.exe tools\coalition_probe.py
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
from src.L5_cognition.coalition import CoalitionWorkspace, ContentNode  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 600
CP = Path("data/state/_coalition.pkl")


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    prev_ign = int(st.workspace.total_ignitions)
    seen = set()
    seen_broadcasts = []
    for _ in range(STEPS):
        cur = st.detector.current_attractor
        pred = st.self_model.predict(int(cur)) if cur is not None else None
        nodes = []
        if cur is not None:
            nodes.append(ContentNode("cur", ("cur", int(cur)), 0.8,
                                     ("place", "self")))
        if pred is not None and cur is not None and int(pred) != int(cur):
            nodes.append(ContentNode("pred", ("pred", int(pred)), 0.7, ("place",)))
        ts = st.drive.last or []
        if ts:
            top = max(ts, key=lambda t: t.amount)
            nodes.append(ContentNode("tension", ("tension", int(top.a), int(top.b)),
                                     min(1.0, float(top.amount) / 100.0), ("body",)))
        nodes.append(ContentNode("growth", ("growth", round(g.pressure, 2)),
                                 g.pressure, ("growth", "self")))
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        before = set(seen)
        st.step()
        uid = st.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        # 更新 growth
        g.update(float(getattr(st, "energy", 0.0)),
                 float(json.loads(Path("data/state/metabolism.json").read_text(
                     encoding="utf-8")).get("floor", 0.25)), bool(new))
        w = ws.compete(nodes)
        if w is not None:
            seen_broadcasts.append({
                "n": len(w.nodes), "tag": w.tag, "content": w.contents,
                "activation": round(w.activation, 3),
            })
    CP.unlink(missing_ok=True)
    coalition_n = sum(1 for r in seen_broadcasts if r["n"] > 1)
    result = {
        "steps": STEPS,
        "broadcasts": len(seen_broadcasts),
        "coalition_broadcasts": coalition_n,
        "single_broadcasts": len(seen_broadcasts) - coalition_n,
        "distinct_contents": len({str(r["content"]) for r in seen_broadcasts}),
        "sample": seen_broadcasts[:8],
        "note": "副本；coalition 机制接状态流，不是 L6 输出。",
    }
    dest = Path("data/exp/coalition_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== coalition 接状态流 ==")
    for k, v in result.items():
        if k != "sample":
            print(f"  {k}: {v}")
    print("  sample:", result["sample"][:4])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
