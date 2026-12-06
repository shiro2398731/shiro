"""Online logistic-regression gate for state change (2026-12-06).

Standard online logistic regression:
  p(change | x) = sigmoid(w · x)
  w <- w - lr * (p - y) * x

Used to choose between persistence and a transition model. No reward shaping.
"""
from __future__ import annotations

import math


class OnlineLogisticGate:
    def __init__(self, n_features: int, lr: float = 0.1):
        self.w = [0.0] * int(n_features)
        self.lr = float(lr)

    @staticmethod
    def _sigmoid(z: float) -> float:
        if z >= 0:
            ez = math.exp(-z)
            return 1.0 / (1.0 + ez)
        ez = math.exp(z)
        return ez / (1.0 + ez)

    def predict_proba(self, x) -> float:
        if len(x) != len(self.w):
            return 0.5
        z = 0.0
        for wi, xi in zip(self.w, x):
            z += float(wi) * float(xi)
        return self._sigmoid(z)

    def update(self, x, y) -> None:
        if len(x) != len(self.w):
            return
        p = self.predict_proba(x)
        err = p - float(y)
        for i in range(len(self.w)):
            self.w[i] -= self.lr * err * float(x[i])
