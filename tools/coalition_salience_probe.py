r"""coalition + 乘积显著度（副本，2026-12-02）。

节点 activation 不再固定：
  salience = intensity * novelty * goal
- intensity：该内容自身强度
- novelty：该 key 近期出现越少越高
- goal：成长压力（当前需要）
然后同标签 coalition 竞争；看广播内容是否变化。

不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/coalition_salience_probe.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.coalition import CoalitionWorkspace, ContentNode  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.salience import product_salience  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 600
CP = Path("data/state/_coal_sal.pkl")


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    wm = WorkingMemory = None  # noqa: F841
    seen_counts = Counter()
    intensity_hist: dict[str, list[float]] = {}
    seen_uids = set()
    broadcasts = []
    for _ in range(STEPS):
        cur = st.detector.current_attractor
        pred = st.self_model.predict(int(cur)) if cur is not None else None
        ts = st.drive.last or []
        top = max(ts, key=lambda t: t.amount) if ts else None
        grow = max(0.0, min(1.0, g.pressure))
        candidates = []
        if cur is not None:
            candidates.append(("cur", ("cur", int(cur)), 0.8,
                               ("place", "self")))
        if pred is not None and cur is not None and int(pred) != int(cur):
            candidates.append(("pred", ("pred", int(pred)), 0.6, ("place",)))
        if top is not None:
            candidates.append(("tension", ("tension", int(top.a), int(top.b)),
                               0.5, ("body",)))
        candidates.append(("growth", ("growth", round(g.pressure, 2)),
                           grow, ("growth", "self")))
        nodes = []
        for key, content, intensity, tags in candidates:
            n = seen_counts[content]
            novelty = 1.0 / (1.0 + n)
            hist = intensity_hist.setdefault(key, [])
            mean = sum(hist[-32:]) / max(1, len(hist[-32:]))
            # 精度：当前强度相对自己近期均值；再压回 [0,1]
            precision = min(1.0, intensity / (mean + 1e-6) / 2.0) if mean > 0 else 0.5
            hist.append(float(intensity))
            goal = 1.0 if "growth" in tags else 0.5 + 0.5 * grow
            act = product_salience(precision, novelty, goal)
            nodes.append(ContentNode(key, content, act, tags))
            seen_counts[content] += 1

        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        before = set(seen_uids)
        st.step()
        uid = st.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen_uids.add(int(uid))
        g.update(float(getattr(st, "energy", 0.0)),
                 float(json.loads(Path("data/state/metabolism.json").read_text(
                     encoding="utf-8")).get("floor", 0.25)), bool(new))
        w = ws.compete(nodes)
        if w is not None:
            broadcasts.append({"n": len(w.nodes), "tag": w.tag,
                                "content": w.contents,
                                "activation": round(w.activation, 4)})
    CP.unlink(missing_ok=True)
    coalition_n = sum(1 for r in broadcasts if r["n"] > 1)
    result = {
        "steps": STEPS,
        "broadcasts": len(broadcasts),
        "coalition_broadcasts": coalition_n,
        "single_broadcasts": len(broadcasts) - coalition_n,
        "distinct_contents": len({str(r["content"]) for r in broadcasts}),
        "sample": broadcasts[:8],
        "note": "副本；乘积显著度驱动 coalition，不是 L6 输出。",
    }
    dest = Path("data/exp/coalition_salience_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 乘积显著度 coalition ==")
    for k, v in result.items():
        if k != "sample":
            print(f"  {k}: {v}")
    print("  sample:", result["sample"][:4])
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
