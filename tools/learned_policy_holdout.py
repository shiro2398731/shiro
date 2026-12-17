r"""E2b：held-out 状态上的学习策略（副本，2026-12-02）。

先采 6 个不同起始状态，前 4 个训练、后 2 个 held-out。
共享一个线性 Q；训练中 ε-greedy，评估 greedy。
看它是否在没见过的状态上仍守住 floor、并比固定 HOLD/LEAVE 好。

不接 LLM/prompt；不改真机；奖励函数明写。

Run: .\.venv\Scripts\python.exe tools\learned_policy_holdout.py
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

STATES = 6
TRAIN_STATES = 4
TRAIN_STEPS = 1200
EVAL_STEPS = 800
CP = Path("data/state/_learned_holdout.pkl")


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
    for _ in range(EVAL_STEPS):
        if mode == "hold":
            a = HOLD
        elif mode == "leave":
            a = LEAVE
        else:
            a = int(np.argmax(q @ phi(c)))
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
            "regions": len(seen), "edges": len(c.graph)}


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    floor_v = floor()
    states = []
    for i in range(STATES):
        states.append(clone_fast(base))
        base.landscape.set_noise_amplitude(0.02 * base.exploration_gain)
        base.step()
    CP.unlink(missing_ok=True)

    q = np.zeros((2, 5))
    for i, s in enumerate(states[:TRAIN_STATES]):
        q = train_one(s, q, floor_v, 100 + i)

    results = {"floor": floor_v, "train_states": TRAIN_STATES,
               "eval": []}
    for i, s in enumerate(states[TRAIN_STATES:]):
        for mode in ("hold", "leave", "learn"):
            results["eval"].append(evaluate(s, mode, q, floor_v, 200 + i))
    results["q_hold"] = [round(float(x), 4) for x in q[0]]
    results["q_leave"] = [round(float(x), 4) for x in q[1]]

    dest = Path("data/exp/learned_policy_holdout.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(results, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== held-out 学习策略 ==")
    print("floor", floor_v)
    for i in range(TRAIN_STATES, STATES):
        rows = [r for r in results["eval"] if r["mode"] in ("hold", "leave", "learn")]
    for r in results["eval"]:
        print(r)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
