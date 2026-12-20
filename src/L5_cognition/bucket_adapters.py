"""Stage H: hashed-bucket residual adapters (all features, tiny adapter).

A frozen shared base W (dim D) plus per-task bucket residual delta (dim M):
logit = W.ids.sum() + b + delta[ids % M].sum() + delta_b.
All feature ids participate; no high-frequency top-k selection and no index
array needs to be stored. Persistent adapter bytes: M*weight_bytes + bias
(+ scale for int8).
"""
from __future__ import annotations

import math
import random
from typing import Any

import numpy as np

from .learning_space import HashHead, _sigmoid, encode_dataset, evaluate_head, train_epoch


def _bucket_logit(base: HashHead, delta: np.ndarray, delta_b: float, ids: list[int]) -> float:
    z = base.predict(ids)
    if ids:
        z += float(delta[np.asarray(ids, dtype=np.intp) % len(delta)].sum())
    return z + float(delta_b)


def _eval_bucket(base: HashHead, delta: np.ndarray, delta_b: float,
                 encoded: list[tuple[list[int], int]]) -> dict[str, Any]:
    correct = tp = tn = fp = fn = 0
    for ids, y in encoded:
        pred = 1 if _bucket_logit(base, delta, delta_b, ids) > 0 else 0
        correct += int(pred == y)
        tp += int(pred == 1 and y == 1)
        tn += int(pred == 0 and y == 0)
        fp += int(pred == 1 and y == 0)
        fn += int(pred == 0 and y == 1)
    n = max(1, len(encoded))
    recalls = []
    if tp + fn:
        recalls.append(tp / (tp + fn))
    if tn + fp:
        recalls.append(tn / (tn + fp))
    return {"n": len(encoded), "acc": correct / n,
            "bal_acc": sum(recalls) / len(recalls) if recalls else 0.0,
            "confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn}}


def run_shared_base_bucket_adapters(tasks: dict[str, dict[str, list[tuple[Any, Any, int]]]],
                                    order: list[str] | tuple[str, ...],
                                    total_budget: int,
                                    adapter_m: int = 512,
                                    epochs: int = 3,
                                    lr: float = 0.08,
                                    seed: int = 42,
                                    base_lr_ratio: float = 0.0,
                                    adapter_quant: str = "none",
                                    base_quant: str = "none") -> dict[str, Any]:
    order = list(order)
    if not order:
        raise ValueError("empty order")
    if total_budget < 1 or adapter_m < 1:
        raise ValueError("bad budget/adapter_m")
    if adapter_quant not in ("none", "fp16", "int8") or base_quant not in ("none", "fp16", "int8"):
        raise ValueError("bad quant mode")
    dim = int(total_budget)
    m = int(adapter_m)
    encoded = {name: {"train": encode_dataset(tasks[name]["train"], dim),
                       "dev": encode_dataset(tasks[name]["dev"], dim)} for name in order}
    base = HashHead(dim)
    rng = random.Random(seed)
    curve: list[dict[str, Any]] = []
    seen: list[str] = []
    first = order[0]
    seen.append(first)
    for epoch in range(1, epochs + 1):
        train_epoch(base, encoded[first]["train"], rng, lr)
        ev = evaluate_head(base, encoded[first]["dev"])
        curve.append({"after": first, "epoch": epoch,
                      "acc": {first: float(ev["acc"])}, "bal_acc": {first: float(ev["bal_acc"])}})
    adapters: dict[str, dict[str, Any]] = {}
    for name in order[1:]:
        seen.append(name)
        delta = np.zeros(m, dtype=np.float32)
        delta_b = np.float32(0.0)
        for epoch in range(1, epochs + 1):
            idx = list(range(len(encoded[name]["train"])))
            rng.shuffle(idx)
            for i in idx:
                ids, y = encoded[name]["train"][i]
                g = np.float32(_sigmoid(_bucket_logit(base, delta, delta_b, ids)) - int(y))
                if ids:
                    buckets = np.asarray(ids, dtype=np.intp) % m
                    np.add.at(delta, buckets, np.float32(-lr) * g)
                delta_b -= np.float32(lr) * g
                if base_lr_ratio > 0 and g != 0.0:
                    if ids:
                        arr = np.asarray(ids, dtype=np.intp)
                        base.W[arr] -= np.float32(lr * base_lr_ratio) * g
                    base.b -= np.float32(lr * base_lr_ratio) * g
            accs: dict[str, float] = {}
            baccs: dict[str, float] = {}
            for t in seen:
                if t == first:
                    ev = evaluate_head(base, encoded[t]["dev"])
                elif t == name:
                    ev = _eval_bucket(base, delta, delta_b, encoded[t]["dev"])
                else:
                    ad = adapters[t]
                    ev = _eval_bucket(base, ad["delta"], ad["delta_b"], encoded[t]["dev"])
                accs[t] = float(ev["acc"]); baccs[t] = float(ev["bal_acc"])
            curve.append({"after": name, "epoch": epoch, "acc": accs, "bal_acc": baccs})
        adapters[name] = {"delta": delta, "delta_b": delta_b}
    final_unquantized: dict[str, dict[str, Any]] = {}
    for name in order:
        if name == first:
            final_unquantized[name] = evaluate_head(base, encoded[name]["dev"])
        else:
            ad = adapters[name]
            final_unquantized[name] = _eval_bucket(base, ad["delta"], ad["delta_b"], encoded[name]["dev"])
    if base_quant == "fp16":
        base_eval = HashHead(dim)
        base_eval.W = base.W.astype(np.float16).astype(np.float32)
        base_eval.b = base.b
    elif base_quant == "int8":
        base_eval = HashHead(dim)
        scale = float(np.max(np.abs(base.W))) / 127.0 or 1.0
        q = np.clip(np.rint(base.W / scale), -127, 127).astype(np.int8)
        base_eval.W = q.astype(np.float32) * scale
        base_eval.b = base.b
    else:
        base_eval = base
    def quant_delta(d: np.ndarray) -> np.ndarray:
        if adapter_quant == "fp16":
            return d.astype(np.float16).astype(np.float32)
        if adapter_quant == "int8":
            s = float(np.max(np.abs(d))) / 127.0 or 1.0
            q = np.clip(np.rint(d / s), -127, 127).astype(np.int8)
            return q.astype(np.float32) * s
        return d
    if adapter_quant != "none" or base_quant != "none":
        final: dict[str, dict[str, Any]] = {}
        for name in order:
            if name == first:
                final[name] = evaluate_head(base_eval, encoded[name]["dev"])
            else:
                ad = adapters[name]
                final[name] = _eval_bucket(base_eval, quant_delta(ad["delta"]), ad["delta_b"], encoded[name]["dev"])
    else:
        final = final_unquantized
    forgetting = {}
    for name in order:
        point = next(c for c in reversed(curve) if c["after"] == name)
        ref_acc, ref_b = point["acc"][name], point["bal_acc"][name]
        forgetting[name] = {"acc_ref_after_learning": float(ref_acc), "acc_final": float(final[name]["acc"]),
                            "acc_drop": float(ref_acc - final[name]["acc"]),
                            "bal_acc_ref_after_learning": float(ref_b), "bal_acc_final": float(final[name]["bal_acc"]),
                            "bal_acc_drop": float(ref_b - final[name]["bal_acc"])}
    if adapter_quant == "fp16":
        adapter_bytes = sum(int(2 * m + 4) for _ in adapters.values())
    elif adapter_quant == "int8":
        adapter_bytes = sum(int(m + 8) for _ in adapters.values())
    else:
        adapter_bytes = sum(int(4 * m + 4) for _ in adapters.values())
    if base_quant == "fp16":
        base_bytes = int(2 * dim + 4)
    elif base_quant == "int8":
        base_bytes = int(dim + 8)
    else:
        base_bytes = base.nbytes()
    return {"mode": "shared_base_bucket_adapters", "total_budget_slots": dim, "per_head_dim": dim,
            "adapter_m": m, "adapter_quant": adapter_quant, "base_quant": base_quant,
            "adapter_bytes": adapter_bytes, "base_bytes": base_bytes,
            "memory_bytes": base_bytes + adapter_bytes, "total_memory_bytes": base_bytes + adapter_bytes,
            "base_lr_ratio": float(base_lr_ratio), "epochs": epochs, "lr": lr, "seed": seed, "order": order,
            "counts": {name: {"train": len(tasks[name]["train"]), "dev": len(tasks[name]["dev"])} for name in order},
            "final": final, "final_unquantized": final_unquantized, "forgetting": forgetting, "curve": curve,
            "adapters": {name: {"m": m} for name in adapters}}
