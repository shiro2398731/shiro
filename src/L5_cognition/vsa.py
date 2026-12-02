r"""VSA / 超维绑定（副本模块，2026-12-02）。

动机：线性标量不能同时表示“地点 + 安全 + 成长需要”的关系。
VSA 用绑定（逐元素乘）+ 叠加（符号和）把多个 role-filler 关系放进一个向量；
解绑可以取回某个 role 的内容。它是关系表示，不是 LLM，不是语言。

只实现最小算子，后续再决定是否接入 L5。
"""

from __future__ import annotations

import numpy as np


class BipolarVSA:
    def __init__(self, dim: int = 1024, seed: int = 0):
        self.dim = int(dim)
        self.rng = np.random.default_rng(seed)

    def vector(self) -> np.ndarray:
        return self.rng.choice([-1.0, 1.0], size=self.dim)

    @staticmethod
    def bind(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return a * b

    @staticmethod
    def bundle(vectors: list[np.ndarray]) -> np.ndarray:
        if not vectors:
            return np.zeros(0)
        s = np.sum(vectors, axis=0)
        out = np.sign(s)
        out[out == 0] = 1.0
        return out

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        if a.size == 0 or b.size == 0:
            return 0.0
        return float(np.dot(a, b) / a.size)


class SituationCode:
    """place / safe / grow / target 的 role-filler 编码。"""

    def __init__(self, vsa: BipolarVSA):
        self.vsa = vsa
        self.roles = {
            "place": vsa.vector(),
            "safe": vsa.vector(),
            "grow": vsa.vector(),
            "target": vsa.vector(),
        }

    def encode(self, **kwargs) -> np.ndarray:
        parts = []
        for role, vec in self.roles.items():
            filler = kwargs.get(role)
            if filler is None:
                continue
            parts.append(self.vsa.bind(vec, filler))
        return self.vsa.bundle(parts)

    def decode(self, code: np.ndarray, role: str) -> np.ndarray:
        # 绑定是自逆的：role * (role * filler) = filler
        return self.vsa.bind(code, self.roles[role])
