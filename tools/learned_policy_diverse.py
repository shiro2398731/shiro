r"""E2c：多样化状态 + held-out 学习（副本，2026-12-02）。

上一版失败原因：6 个训练状态只差 1 步，分布退化成同一个点。
本版先用不同动作历史造出能量/张力/区域差异明显的状态，再 4 训 2 测。

不接 LLM/prompt；不改真机；奖励函数明写。

Run: .\.venv\Scripts\python.exe tools\learned_policy_diverse.py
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
from src.L5_cognition.sandbox import clone_fast  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STATES = 8
TRAIN_STATES = 6
TRAIN_STEPS = 1200
EVAL_STEPS = 800
CP = Path("data/state/_policy_diverse.pkl")


def floor() -> float:
    try:
        return float(json.loads(Path("data/state/metabolism.json").read_text(
            encoding="utf-8")).get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def phi(st: Stream) -> np.ndarray:
    ts = [float(t.amount) for t in (st.drive.last or [])]
    return np.array([1.0, float(getattr(st, "energy", 0.0)),
                     sum(ts) / 1000.0, (max(ts) if ts else 0.0) / 1000.0,
                     float(getattr(getattr(st, "attention", None),
                                   "recent_bits", 0.0))])


def reward(st: Stream, floor_v: float, new_region: bool) -> float:
    ts = [float(t.amount) for t in (st.drive.last or [])]
    r = -sum(ts) / 1000.0
    r -= 100.0 * max(0.0, floor_v - float(getattr(st, "energy", 0.0)))
    if new_region:
        r += 5.0
    return float(r)


def diversify(base: Stream, i: int) -> Stream:
    """用不同动作历史造状态：交替 LEAVE/HOLD，长度不同。"""
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(3000 + i)
    for j in range(i * 60):
        c.actions.choose = lambda *a, **k: LEAVE if j % 2 == 0 else HOLD
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
    return c


def train_one(state: Stream, q: np.ndarray, floor_v: float, seed: int) -> np.ndarray:
    c = clone_fast(state)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    rng = np.random.default_rng(seed + 1)
    seen = set()
    f = phi(c)
    a_prev = None
    for i in range(TRAIN_STEPS):
        eps = max(0.05, 0.30 * (1 - i / TRAIN_STEPS))
        a = int(rng.integers(0, 2)) if rng.random() < eps else int(np.argmax(q @ f))
        c.actions.choose = lambda *args, **k: a
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
        uid = c.detector.current_attractor
        new = uid is not None and int(uid) not in seen
        if uid is not None:
            seen.add(int(uid))
        r = reward(c, floor_v, new)
        f2 = phi(c)
        if a_prev is not None:
            q[a_prev] += 0.01 * (r + 0.95 * np.max(q @ f2) - q[a_prev] @ f) * f
        f, a_prev = f2, a
    return q


def evaluate(state: Stream, mode: str, q: np.ndarray, floor_v: float, seed: int) -> dict:
    c = clone_fast(state)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(seed)
    seen, min_e, total_r = set(), 1.0, 0.0
    actions = []
    for _ in range(EVAL_STEPS):
        if mode == "hold":
            a = HOLD
        elif mode == "leave":
            a = LEAVE
        else:
            a = int(np.argmax(q @ phi(c)))
        actions.append(a)
        c.actions.choose = lambda *args, **k: a
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        c.step()
        uid = c.detector.current_attractor
        new = uid is not None and int(uid) not in seen
        if uid is not None:
            seen.add(int(uid))
        min_e = min(min_e, float(getattr(c, "energy", 0.0)))
        total_r += reward(c, floor_v, new)
    return {"mode": mode, "min_energy": round(min_e, 4),
            "mean_reward": round(total_r / EVAL_STEPS, 4),
            "regions": len(seen), "edges": len(c.graph),
            "leave_share": round(float(np.mean([x == LEAVE for x in actions])), 4)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    floor_v = floor()
    states = [diversify(base, i) for i in range(STATES)]
    CP.unlink(missing_ok=True)

    q = np.zeros((2, 5))
    for i, s in enumerate(states[:TRAIN_STATES]):
        q = train_one(s, q, floor_v, 500 + i)

    out = {"floor": floor_v, "train_states": TRAIN_STATES,
           "q_hold": [round(float(x), 4) for x in q[0]],
           "q_leave": [round(float(x), 4) for x in q[1]],
           "state_diversity": [
               {"min_energy": round(float(s.energy), 4),
                "tension": round(sum(float(t.amount) for t in (s.drive.last or [])), 1)}
               for s in states], "eval": []}
    for i, s in enumerate(states[TRAIN_STATES:]):
        for mode in ("hold", "leave", "learn"):
            out["eval"].append(evaluate(s, mode, q, floor_v, 700 + i))
    dest = Path("data/exp/learned_policy_diverse.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 多样化 held-out ==")
    print("floor", floor_v, "states", len(states))
    for r in out["eval"]:
        print(r)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
