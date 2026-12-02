r"""显著度算子（依据 KAINE/LIDA 的乘积形式，2026-12-02）。

priority = clip(intensity * novelty * goal)
arousal contrast: 可选自适应增益，单调，不改变排序。

不是“因素相加”；单一因素为 0 就不显著。只做算子/测试，不接真机。
"""

from __future__ import annotations

import math


def _clamp(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def arousal_contrast(p: float, gain: float) -> float:
    p = _clamp(p)
    if gain <= 1e-9:
        return p
    lo = _sigmoid(-0.5 * gain)
    hi = _sigmoid(0.5 * gain)
    return _clamp((_sigmoid(gain * (p - 0.5)) - lo) / (hi - lo))


def product_salience(intensity: float, novelty: float, goal: float,
                     arousal_gain: float = 0.0) -> float:
    priority = _clamp(float(intensity)) * _clamp(float(novelty)) * _clamp(float(goal))
    priority = _clamp(priority)
    return arousal_contrast(priority, float(arousal_gain))
