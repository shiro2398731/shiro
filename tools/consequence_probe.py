r"""E1b：反事实后果探针（副本，2026-12-02）。

真机账本 134 步全 hold，动作没有多样性，判断不可辨识。
本工具在副本同一起点强制 HOLD / LEAVE，各跑一段，量后果差。

不是她的经历，是反事实数据；只用于回答“判断有没有可学的信号”。
不接 L6、不接 LLM/prompt、不改真机。

Run: .\.venv\Scripts\python.exe tools\consequence_probe.py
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
from src.L5_cognition.action import HOLD, LEAVE  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L3_memory.experience import snapshot  # noqa: E402

STEPS = 120
SRC = Path("data/state/l5.pkl")


def branch(forced: int):
    cp = Path(f"data/state/_caus_{forced}.pkl")
    shutil.copyfile(SRC, cp)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=cp.name)
    st.actions.choose = lambda *a, **k: forced
    rows = []
    for _ in range(STEPS):
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        pre = snapshot(st)
        st.step()
        post = snapshot(st)
        rows.append({
            "pre": pre, "post": post,
            "d_energy": round(post["energy"] - pre["energy"], 6),
            "d_tension": round(post["tension_sum"] - pre["tension_sum"], 5),
            "transition": pre["uid"] != post["uid"],
        })
    cp.unlink(missing_ok=True)
    return rows


def summarize(name: str, rows: list[dict]) -> dict:
    n = len(rows)
    return {
        "name": name,
        "n": n,
        "mean_d_tension": round(sum(r["d_tension"] for r in rows) / n, 5),
        "mean_d_energy": round(sum(r["d_energy"] for r in rows) / n, 6),
        "transitions": sum(1 for r in rows if r["transition"]),
        "unique_uid": len({r["post"]["uid"] for r in rows}),
    }


def main() -> int:
    hold = summarize("hold", branch(HOLD))
    leave = summarize("leave", branch(LEAVE))
    gap = round(hold["mean_d_tension"] - leave["mean_d_tension"], 5)
    result = {
        "steps": STEPS,
        "hold": hold,
        "leave": leave,
        "tension_gap_hold_minus_leave": gap,
        "identifiable": bool(hold["transitions"] != leave["transitions"]
                             or abs(gap) > 1e-6),
        "note": "副本反事实，不是她的经历；只判断有没有可学信号。",
    }
    dest = Path("data/exp/consequence_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 反事实后果探针 ==")
    for k, v in result.items():
        print(f"  {k}: {v}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
