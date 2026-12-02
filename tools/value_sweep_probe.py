r"""E1e：价值权重扫描（2026-12-02）。

长期后果已经显示 HOLD/LEAVE 非支配：
- HOLD 省能量；
- LEAVE 多探索，长期张力可能更低。

本工具不替她定价值，只扫一个价值族：
  U(a) = (1-α) * 稳态得分 + α * 探索得分
看 α 在哪让动作翻转；翻转点存在 => 判断必须有价值，不是数据自带的答案。

只读已有 horizon 数据；不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools/value_sweep_probe.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

SRC = Path("data/exp/horizon_tradeoff_probe.json")


def _norm_higher(v: float, lo: float, hi: float) -> float:
    if hi == lo:
        return 0.5
    return (v - lo) / (hi - lo)


def _norm_lower(v: float, lo: float, hi: float) -> float:
    return 1.0 - _norm_higher(v, lo, hi)


def score_pair(hold: dict, leave: dict, alpha: float) -> dict:
    ts = (hold["mean_tension"], leave["mean_tension"])
    es = (hold["final_energy"], leave["final_energy"])
    rs = (hold["regions_visited"], leave["regions_visited"])
    gs = (hold["graph_edges"], leave["graph_edges"])
    t_lo, t_hi = min(ts), max(ts)
    e_lo, e_hi = min(es), max(es)
    r_lo, r_hi = min(rs), max(rs)
    g_lo, g_hi = min(gs), max(gs)

    def u(a: dict) -> float:
        homeo = (_norm_lower(a["mean_tension"], t_lo, t_hi)
                 + _norm_higher(a["final_energy"], e_lo, e_hi)) / 2.0
        explore = (_norm_higher(a["regions_visited"], r_lo, r_hi)
                   + _norm_higher(a["graph_edges"], g_lo, g_hi)) / 2.0
        return (1.0 - alpha) * homeo + alpha * explore

    uh, ul = u(hold), u(leave)
    chosen = "hold" if uh >= ul else "leave"
    return {"alpha": round(alpha, 3), "u_hold": round(uh, 6),
            "u_leave": round(ul, 6), "chosen": chosen}


def main() -> int:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    rows = data.get("summary", {}).get("summary", [])
    if not rows:
        rows = data.get("summary", [])
    sweeps = []
    for row in rows:
        h, l = row["hold"], row["leave"]
        curve = [score_pair(h, l, i / 100.0) for i in range(101)]
        changes = []
        prev = curve[0]["chosen"]
        for p in curve[1:]:
            if p["chosen"] != prev:
                changes.append({"alpha": p["alpha"], "from": prev, "to": p["chosen"]})
                prev = p["chosen"]
        sweeps.append({
            "horizon": row["horizon"],
            "curve": curve,
            "changes": changes,
            "value_sensitive": bool(changes),
        })
    result = {
        "source": str(SRC),
        "alpha_meaning": "0=只看稳态(张力/能量); 1=只看探索(区域/边)",
        "sweeps": sweeps,
        "note": "这是价值族扫描，不是她本人的价值；不接 L6/LLM/prompt。",
    }
    dest = Path("data/exp/value_sweep_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 价值权重扫描 ==")
    for s in sweeps:
        print(f"  H={s['horizon']}: changes={s['changes']}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
