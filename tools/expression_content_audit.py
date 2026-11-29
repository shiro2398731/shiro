r"""表达内容审计（2026-11-29，只读副本）。

问题：L5 广播给 L6 的只有区域编号，所以“说话”只能变成位置报告。
本工具检查她内部还有哪些**非位置**的量：点火、张力对、自我预测误差、注意。
只记录，不生成句子、不接 LLM。

Run: .\.venv\Scripts\python.exe tools/expression_content_audit.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = int(os.environ.get("SHIRO_EXPR_STEPS", "400"))
CP = Path("data/state/_audit_expression.pkl")


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    events = []
    prev_ign = int(st.workspace.total_ignitions)
    prev_uid = st.detector.current_attractor
    for _ in range(STEPS):
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        uid = st.detector.current_attractor
        ign = int(st.workspace.total_ignitions) - prev_ign
        transition = uid is not None and uid != prev_uid
        if ign > 0 or transition:
            ts = sorted(st.drive.last, key=lambda t: t.amount, reverse=True)
            top = ts[0] if ts else None
            sm = st.self_model
            events.append({
                "transition": bool(transition),
                "ignition": int(ign > 0),
                "uid": None if uid is None else int(uid),
                "action": int(st._action),
                "tension_pair": None if top is None else [int(top.a), int(top.b)],
                "tension_amount": None if top is None else round(float(top.amount), 3),
                "attention_bits": round(float(st.attention.recent_bits), 4),
                "self_total": round(float(getattr(sm, "_total", 0.0)), 1),
            })
        prev_ign = int(st.workspace.total_ignitions)
        prev_uid = uid
    CP.unlink(missing_ok=True)

    n = len(events)
    ign = sum(e["ignition"] for e in events)
    trans = sum(e["transition"] for e in events)
    pairs = Counter(tuple(e["tension_pair"]) for e in events if e["tension_pair"])
    out = {
        "steps": STEPS,
        "events": n,
        "transitions": trans,
        "ignitions": ign,
        "distinct_tension_pairs": len(pairs),
        "top_pairs": [{"pair": list(k), "n": v} for k, v in pairs.most_common(5)],
        "distinct_uids": len({e["uid"] for e in events if e["uid"] is not None}),
        "self_model_total": events[-1]["self_total"] if events else 0.0,
        "sample": events[:3],
    }
    dest = Path("data/exp/expression_content_audit.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"summary": out, "events": events},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    print("== 表达内容审计（副本 %d 步）==" % STEPS)
    for k, v in out.items():
        if k != "sample":
            print(f"  {k}: {v}")
    print("  样本:")
    for e in events[:3]:
        print("   ", e)
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

