r"""workspace 抑制 → intent（副本，2026-12-02）。

真实状态流上统计：
- 没有联盟过阈值 -> inhibited，无 intent；
- 过阈值 -> 按广播内容产生 hold/leave intent。
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/intent_gate_probe.py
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
from src.L5_cognition.candidates import collect_candidates  # noqa: E402
from src.L5_cognition.coalition import CoalitionWorkspace  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.intent import select_intent  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 400
CP = Path("data/state/_intent_gate.pkl")


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    ws = CoalitionWorkspace(threshold=0.0, adaptive_threshold=True)
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    inhibited = 0
    kinds = {"hold": 0, "leave": 0}
    reasons = {"growth": 0, "broadcast": 0}
    for _ in range(STEPS):
        cands = collect_candidates(st, prev, g)
        win = ws.compete(cands)
        intent = select_intent(win, float(getattr(st, "energy", 0.0)),
                               0.25, g.pressure)
        if intent is None:
            inhibited += 1
        else:
            kinds[intent.kind] = kinds.get(intent.kind, 0) + 1
            reasons[intent.reason] = reasons.get(intent.reason, 0) + 1
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        g.update(float(getattr(st, "energy", 0.0)), 0.25, False)
        prev["tension"] = tension_sum(st)
    CP.unlink(missing_ok=True)
    result = {"steps": STEPS, "inhibited": inhibited,
              "intents": kinds, "reasons": reasons,
              "note": "副本；workspace 阈值抑制到 intent。"}
    dest = Path("data/exp/intent_gate_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== workspace → intent ==")
    for k, v in result.items():
        print(f"  {k}: {v}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
