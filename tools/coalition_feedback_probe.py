r"""coalition 广播反馈（副本，2026-12-02）。

KAINE：被广播的内容会成为下一轮共享状态，改变后续竞争。
这里只做一个可测版本：
- 被广播到的来源 access_count += 1；
- 下一轮 activation = 基础 activation / (1 + access_count)；
- 对照 no_feedback：同样状态，但访问不改变竞争。

看广播是否轮换（distinct combinations / 最大占比 / 熵），
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/coalition_feedback_probe.py
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.candidates import collect_candidates  # noqa: E402
from src.L5_cognition.coalition import CoalitionWorkspace, ContentNode, top_coalitions  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 600
CP = Path("data/state/_coal_feedback.pkl")


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def run(base: Stream, feedback: bool, seed: int) -> dict:
    st = Stream(read_config=True)
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    assert persist.load_l5(st, name=CP.name)
    st.rng = __import__("numpy").random.default_rng(seed)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    access = Counter()
    patterns = []
    for _ in range(STEPS):
        cands = collect_candidates(st, prev, g)
        if feedback:
            adjusted = []
            for n in cands:
                act = float(n.activation) / (1.0 + access[n.key])
                adjusted.append(ContentNode(n.key, n.content, act, n.tags))
            cands = adjusted
        wins = top_coalitions(ws, cands, k=2)
        shown = []
        for w in wins:
            shown.extend(n.key for n in w.nodes)
        patterns.append(tuple(sorted(set(shown))))
        if feedback and wins:
            # 只衰减本轮赢家；top-k 里其他束下一轮仍可竞争。
            for key in {n.key for n in wins[0].nodes}:
                access[key] += 1
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        uid = st.detector.current_attractor
        g.update(float(getattr(st, "energy", 0.0)),
                 float(json.loads(Path("data/state/metabolism.json").read_text(
                     encoding="utf-8")).get("floor", 0.25)), False)
        prev["tension"] = tension_sum(st)
    CP.unlink(missing_ok=True)
    counts = Counter(patterns)
    total = sum(counts.values())
    ent = -sum((c / total) * math.log2(c / total) for c in counts.values() if c)
    top_share = max(counts.values()) / total if counts else 0.0
    return {"feedback": feedback, "seed": seed,
            "distinct_patterns": len(counts),
            "top_pattern_share": round(top_share, 4),
            "entropy_bits": round(ent, 4),
            "access": dict(access)}


def main() -> int:
    base = Stream(read_config=True)
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    assert persist.load_l5(base, name=CP.name)
    CP.unlink(missing_ok=True)
    rows = [run(base, fb, 71) for fb in (False, True)]
    result = {"steps": STEPS, "rows": rows,
              "note": "副本；广播访问反馈，不是 L6。"}
    dest = Path("data/exp/coalition_feedback_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 广播反馈 ==")
    for r in rows:
        print(r)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
