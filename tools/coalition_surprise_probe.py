r"""惊讶驱动的 coalition（副本，2026-12-02）。

节点 activation = 相对上一步的变化量（预测误差/惊讶），不手设固定 activation：
- place：uid 是否改变
- tension：张力总量变化
- growth：成长压力变化
- pred：自我模型预测与实际不一致

同标签成束；竞争广播。
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools\coalition_surprise_probe.py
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
CP = Path("data/state/_coal_surprise.pkl")


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    prev_uid = st.detector.current_attractor
    prev_t = tension_sum(st)
    prev_p = g.pressure
    seen = set()
    broadcasts = []
    for _ in range(STEPS):
        pred = st.self_model.predict(int(prev_uid)) if prev_uid is not None else None
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        before = set(seen)
        st.step()
        uid = st.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        g.update(float(getattr(st, "energy", 0.0)),
                 float(json.loads(Path("data/state/metabolism.json").read_text(
                     encoding="utf-8")).get("floor", 0.25)), bool(new))
        cur_t = tension_sum(st)
        nodes = []
        if uid is not None:
            # uid change is a large surprise; staying is not a report worth broadcasting.
            n = 1.0 if uid != prev_uid else 0.0
            if n > 0:
                nodes.append(ContentNode("cur", ("cur", int(uid)), n, ("place", "self")))
        if pred is not None and uid is not None and int(pred) != int(uid):
            nodes.append(ContentNode("pred", ("pred", int(pred), int(uid)), 1.0, ("place",)))
        dt = abs(cur_t - prev_t)
        if dt > 1e-9:
            nodes.append(ContentNode("tension", ("tension", round(dt, 3)),
                                     min(1.0, dt / 10.0), ("body",)))
        dp = abs(g.pressure - prev_p)
        if dp > 1e-9:
            nodes.append(ContentNode("growth", ("growth", round(g.pressure, 3)),
                                     min(1.0, dp * 10.0), ("growth", "self")))
        w = ws.compete(nodes)
        if w is not None:
            broadcasts.append({"n": len(w.nodes), "tag": w.tag,
                               "content": w.contents,
                               "activation": round(w.activation, 3)})
        prev_uid, prev_t, prev_p = uid, cur_t, g.pressure
    CP.unlink(missing_ok=True)
    coalition_n = sum(1 for r in broadcasts if r["n"] > 1)
    result = {
        "steps": STEPS, "broadcasts": len(broadcasts),
        "coalition_broadcasts": coalition_n,
        "single_broadcasts": len(broadcasts) - coalition_n,
        "distinct_contents": len({str(r["content"]) for r in broadcasts}),
        "sample": broadcasts[:8],
        "note": "副本；惊讶驱动 coalition，不是 L6。",
    }
    dest = Path("data/exp/coalition_surprise_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 惊讶驱动 coalition ==")
    for k, v in result.items():
        if k != "sample":
            print(f"  {k}: {v}")
    print("  sample:", result["sample"][:4])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
