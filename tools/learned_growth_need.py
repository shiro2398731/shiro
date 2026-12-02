r"""E3b：用成长压力学习，不给探索 bonus（副本，2026-12-02）。

状态包含 GrowthNeed.pressure；奖励只来自她自己的状态：
  - 张力
  - 跌破 floor
  - 成长压力
没有 new_region +5。

6 个训练状态，2 个 held-out；Q-learning 学 HOLD/LEAVE。
看 held-out 上能否：守 floor + 区域增长，且 leave 随压力/安全变化。

不接 LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools\learned_growth_need.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.action import HOLD, LEAVE  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.sandbox import clone_fast  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STATES = 8
TRAIN_STATES = 6
TRAIN_STEPS = 2500
EVAL_STEPS = 800
CP = Path("data/state/_learn_growth.pkl")


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def phi(st: Stream, g: GrowthNeed) -> np.ndarray:
    ts = [float(t.amount) for t in (st.drive.last or [])]
    return np.array([1.0, float(getattr(st, "energy", 0.0)),
                     sum(ts) / 1000.0, (max(ts) if ts else 0.0) / 1000.0,
                     float(getattr(getattr(st, "attention", None),
                                   "recent_bits", 0.0)),
                     float(g.pressure)])


def reward(st: Stream, g: GrowthNeed, floor_v: float) -> float:
    ts = [float(t.amount) for t in (st.drive.last or [])]
    r = -sum(ts) / 1000.0
    r -= 100.0 * max(0.0, floor_v - float(getattr(st, "energy", 0.0)))
    r -= 5.0 * float(g.pressure)
    return float(r)


def make_state(base: Stream, i: int) -> Stream:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(4000 + i)
    for j in range(i * 60):
        c.actions.choose = lambda *a, **k: LEAVE if j % 3 else HOLD
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
    return c


def train_one(state: Stream, initial_pressure: float, q: np.ndarray,
              floor_v: float, seed: int) -> np.ndarray:
    c = clone_fast(state)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    rng = np.random.default_rng(seed + 1)
    g = GrowthNeed(level=initial_pressure)
    f = phi(c, g)
    e = np.zeros_like(q)
    seen = set()
    for i in range(TRAIN_STEPS):
        eps = max(0.05, 0.30 * (1 - i / TRAIN_STEPS))
        a = int(rng.integers(0, 2)) if rng.random() < eps else int(np.argmax(q @ f))
        c.actions.choose = lambda *args, **k: a
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        before = set(seen)
        c.step()
        uid = c.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        g.update(float(getattr(c, "energy", 0.0)), floor_v, new)
        r = reward(c, g, floor_v)
        f2 = phi(c, g)
        delta = r + 0.95 * np.max(q @ f2) - q[a] @ f
        # accumulating eligibility trace：延迟的成长满足回传到前面的选择
        e[a] += f
        q += 0.01 * delta * e
        e *= 0.95 * 0.50
        f = f2
    return q


def evaluate(state: Stream, initial_pressure: float, mode: str,
             q: np.ndarray, floor_v: float, seed: int) -> dict:
    c = clone_fast(state)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    g = GrowthNeed(level=initial_pressure)
    seen, min_e, total_r = set(), 1.0, 0.0
    leaves = 0
    for _ in range(EVAL_STEPS):
        if mode == "hold":
            a = HOLD
        elif mode == "leave":
            a = LEAVE
        else:
            a = int(np.argmax(q @ phi(c, g)))
        leaves += int(a == LEAVE)
        c.actions.choose = lambda *args, **k: a
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        before = set(seen)
        c.step()
        uid = c.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        g.update(float(getattr(c, "energy", 0.0)), floor_v, new)
        min_e = min(min_e, float(getattr(c, "energy", 0.0)))
        total_r += reward(c, g, floor_v)
    return {"mode": mode, "min_energy": round(min_e, 4),
            "mean_reward": round(total_r / EVAL_STEPS, 4),
            "regions": len(seen), "edges": len(c.graph),
            "leave_share": round(leaves / EVAL_STEPS, 4),
            "final_pressure": round(g.pressure, 4)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    floor_v = floor()
    states = [make_state(base, i) for i in range(STATES)]
    pressures = [round(i * 0.2, 2) for i in range(STATES)]
    CP.unlink(missing_ok=True)

    q = np.zeros((2, 6))
    for i in range(TRAIN_STATES):
        q = train_one(states[i], pressures[i], q, floor_v, 800 + i)

    result = {"floor": floor_v, "train_states": TRAIN_STATES,
              "q_hold": [round(float(x), 4) for x in q[0]],
              "q_leave": [round(float(x), 4) for x in q[1]],
              "init_pressures": pressures, "eval": []}
    for i in range(TRAIN_STATES, STATES):
        for mode in ("hold", "leave", "learn"):
            result["eval"].append(
                evaluate(states[i], pressures[i], mode, q, floor_v, 900 + i))
    result["learn_keeps_floor"] = all(
        r["min_energy"] >= floor_v for r in result["eval"] if r["mode"] == "learn")
    result["learn_grows"] = all(
        r["regions"] > next(h["regions"] for h in result["eval"]
                            if h["mode"] == "hold")
        for r in result["eval"] if r["mode"] == "learn")
    dest = Path("data/exp/learned_growth_need.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 用成长压力量化学习（无 novelty bonus）==")
    for r in result["eval"]:
        print(r)
    print("keeps_floor", result["learn_keeps_floor"],
          "grows", result["learn_grows"])
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
