r"""E2：从经验学策略（副本，2026-12-02）。

不是手写 if。用线性 Q-learning 在副本里学 HOLD/LEAVE：
- 状态特征：energy, tension_sum/1000, tension_max/1000, attention
- 奖励（明说，不藏）：
    -tension/1000
    - 10 * max(0, floor - energy)
    + 5 * 首次到访区域
- ε-greedy 探索训练，然后 greedy 评估。

这是窄的“学会满足双需求”，不是智慧证明。允许失败。

Run: .\.venv\Scripts\python.exe tools/learned_policy_probe.py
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

TRAIN_STEPS = 3000
EVAL_STEPS = 1000
CP = Path("data/state/_learned_policy.pkl")


def load_floor() -> float:
    try:
        d = json.loads(Path("data/state/metabolism.json").read_text(encoding="utf-8"))
        return float(d.get("floor", 0.25))
    except (OSError, ValueError, TypeError):
        return 0.25


def phi(st: Stream) -> np.ndarray:
    ts = [float(t.amount) for t in (st.drive.last or [])]
    return np.array([
        1.0,
        float(getattr(st, "energy", 0.0)),
        sum(ts) / 1000.0,
        (max(ts) if ts else 0.0) / 1000.0,
        float(getattr(getattr(st, "attention", None), "recent_bits", 0.0)),
    ])


def reward(st: Stream, prev_uids: set, floor: float, new_region: bool) -> float:
    ts = [float(t.amount) for t in (st.drive.last or [])]
    r = -sum(ts) / 1000.0
    r -= 100.0 * max(0.0, floor - float(getattr(st, "energy", 0.0)))
    if new_region:
        r += 5.0
    return float(r)


def choose(q: np.ndarray, f: np.ndarray, eps: float, rng) -> int:
    if rng.random() < eps:
        return int(rng.integers(0, 2))
    return int(np.argmax(q @ f))


def run(base: Stream, mode: str, train: bool = False,
        q_init: np.ndarray | None = None) -> tuple[dict, np.ndarray]:
    c = clone_fast(base)
    c.rehearse_every = 0
    c.rng = np.random.default_rng(2026)
    floor = load_floor()
    seen = set()
    q = np.zeros((2, 5)) if q_init is None else np.array(q_init, copy=True)
    rng = np.random.default_rng(1234 if train else 5678)
    steps = TRAIN_STEPS if train else EVAL_STEPS
    prev_f = phi(c)
    prev_a = None
    min_e = 1.0
    total_r = 0.0
    for i in range(steps):
        if mode == "hold":
            a = HOLD
        elif mode == "leave":
            a = LEAVE
        else:
            eps = max(0.05, 0.30 * (1.0 - i / max(steps, 1))) if train else 0.0
            a = choose(q, prev_f, eps, rng)
        c.actions.choose = lambda *args, **k: a
        c.landscape.set_noise_amplitude(0.02 * c.exploration_gain)
        before = set(seen)
        c.step()
        uid = c.detector.current_attractor
        new_region = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        min_e = min(min_e, float(getattr(c, "energy", 0.0)))
        r = reward(c, seen, floor, new_region)
        total_r += r
        if train and mode == "learn" and prev_a is not None:
            f2 = phi(c)
            q[prev_a] += 0.01 * (
                r + 0.95 * np.max(q @ f2) - q[prev_a] @ prev_f
            ) * prev_f
        prev_f = phi(c)
        prev_a = a
    row = {
        "mode": mode,
        "min_energy": round(min_e, 4),
        "mean_reward": round(total_r / steps, 4),
        "regions": len(seen),
        "edges": len(c.graph),
        "q_hold": [round(float(x), 4) for x in q[0]],
        "q_leave": [round(float(x), 4) for x in q[1]],
    }
    return row, q


def main() -> int:
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    base = Stream(read_config=True)
    assert persist.load_l5(base, name=CP.name)
    trained, q = run(base, "learn", train=True)
    evals = [run(base, m)[0] for m in ("hold", "leave")]
    evals.append(run(base, "learn", q_init=q)[0])
    CP.unlink(missing_ok=True)
    result = {"train": trained, "eval": evals, "floor": load_floor(),
              "note": "副本；奖励函数明写；不是智慧证明。"}
    dest = Path("data/exp/learned_policy_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== 从经验学策略 ==")
    print("train", trained)
    for r in evals:
        print("eval", r)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
