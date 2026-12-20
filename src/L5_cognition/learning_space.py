"""Internal continual-learning primitives for the shared-capacity / forgetting study.

Everything here is a small, self-contained hashed-character logistic head.
No external LLM, no pretrained task head, no task-specific magic features.
The same feature hashing namespace is deliberately shared across tasks so that
sequential learning can interfere in the shared-head condition.
"""
from __future__ import annotations

import math
import pickle
import random
import zlib
from typing import Any, Iterable

import numpy as np

DEFAULT_DIM = 16384


def grams(s: Any) -> set[str]:
    s = str(s).strip()
    return {s[i:i + n] for n in (1, 2, 3) for i in range(len(s) - n + 1)}


def feature_ids(a: Any, b: Any, dim: int = DEFAULT_DIM) -> list[int]:
    """Deterministic hashed char n-gram feature ids in [0, dim)."""
    ga, gb = grams(a), grams(b)
    keys: set[str] = set()
    for g in ga:
        keys.add("a:" + g)
    for g in gb:
        keys.add("b:" + g)
    for g in gb - ga:
        keys.add("only:" + g)
    for g in ga & gb:
        keys.add("both:" + g)
    keys.add("ov:" + str(int(10 * len(ga & gb) / max(1, len(gb)))))
    keys.add("len:" + str(int(5 * len(str(b)) / max(1, len(str(a))))))
    return sorted({zlib.crc32(k.encode("utf-8")) % int(dim) for k in keys})


def encode_dataset(rows: Iterable[tuple[Any, Any, int]], dim: int) -> list[tuple[list[int], int]]:
    return [(feature_ids(a, b, dim), int(y)) for a, b, y in rows]


def _sigmoid(z: float) -> float:
    if z < -20.0:
        return 0.0
    if z > 20.0:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


class HashHead:
    """A single logistic readout over the shared hashed feature space."""

    def __init__(self, dim: int):
        self.dim = int(dim)
        self.W = np.zeros(self.dim, dtype=np.float32)
        self.b = np.float32(0.0)

    def predict(self, ids: list[int]) -> float:
        if not ids:
            return float(self.b)
        return float(self.W[np.asarray(ids, dtype=np.intp)].sum() + self.b)

    def update(self, ids: list[int], y: int, lr: float,
               protected: np.ndarray | None = None,
               anchor: np.ndarray | None = None,
               importance: np.ndarray | None = None,
               protect_lambda: float = 0.0) -> None:
        g = np.float32(_sigmoid(self.predict(ids)) - int(y))
        if ids:
            arr = np.asarray(ids, dtype=np.intp)
            if protected is not None:
                arr = arr[~protected[arr]]
            if len(arr) and g != 0.0:
                if anchor is not None and importance is not None and protect_lambda > 0:
                    gvec = np.float32(g) + np.float32(protect_lambda) * importance[arr] * (self.W[arr] - anchor[arr])
                    gvec = np.clip(gvec, np.float32(-20.0), np.float32(20.0))
                    self.W[arr] -= np.float32(lr) * gvec.astype(np.float32)
                else:
                    self.W[arr] -= np.float32(lr) * g
        self.b -= np.float32(lr) * g

    def nbytes(self) -> int:
        return int(self.W.nbytes + self.b.nbytes)


def evaluate_head(head: HashHead, encoded: list[tuple[list[int], int]]) -> dict[str, float | int]:
    correct = 0
    tp = tn = fp = fn = 0
    for ids, y in encoded:
        pred = 1 if head.predict(ids) > 0 else 0
        correct += int(pred == y)
        tp += int(pred == 1 and y == 1)
        tn += int(pred == 0 and y == 0)
        fp += int(pred == 1 and y == 0)
        fn += int(pred == 0 and y == 1)
    n = len(encoded)
    recalls = []
    if tp + fn:
        recalls.append(tp / (tp + fn))
    if tn + fp:
        recalls.append(tn / (tn + fp))
    return {
        "n": n,
        "acc": correct / max(1, n),
        "bal_acc": sum(recalls) / len(recalls) if recalls else 0.0,
        "confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
    }


def train_epoch(head: HashHead, encoded: list[tuple[list[int], int]], rng: random.Random, lr: float,
                protected: np.ndarray | None = None,
                anchor: np.ndarray | None = None,
                importance: np.ndarray | None = None,
                protect_lambda: float = 0.0) -> None:
    order = list(range(len(encoded)))
    rng.shuffle(order)
    for i in order:
        ids, y = encoded[i]
        head.update(ids, y, lr, protected=protected, anchor=anchor,
                    importance=importance, protect_lambda=protect_lambda)


def run_sequential(tasks: dict[str, dict[str, list[tuple[Any, Any, int]]]],
                   order: list[str] | tuple[str, ...],
                   total_budget: int,
                   mode: str = "shared",
                   epochs: int = 3,
                   lr: float = 0.08,
                   seed: int = 42,
                   replay_ratio: float = 0.0,
                   fixed_update: bool = False,
                   protect_mode: str = "none",
                   protect_lambda: float = 1.0,
                   task_lr_decay: float = 1.0) -> dict[str, Any]:
    """Train tasks in order and record after-every-epoch accuracies.

    total_budget is the total number of float32 weight slots for the whole
    sequence.  shared = one head of total_budget.  dedicated = len(order)
    independent heads, each total_budget // len(order).

    replay_ratio > 0 is only meaningful for a shared head: before learning a
    new task, a fixed replay buffer of round(replay_ratio * n_new) training
    rows per old task is kept. Every later epoch mixes those rows into the
    gradient step list (extra compute). Models never see dev/frozen rows.
    """
    if mode not in ("shared", "dedicated"):
        raise ValueError("mode must be shared or dedicated")
    if replay_ratio < 0:
        raise ValueError("replay_ratio must be >= 0")
    if protect_mode not in ("none", "freeze", "l2"):
        raise ValueError("protect_mode must be none, freeze or l2")
    if task_lr_decay <= 0:
        raise ValueError("task_lr_decay must be > 0")
    order = list(order)
    for name in order:
        if name not in tasks:
            raise KeyError(name)
    total_budget = int(total_budget)
    if total_budget < len(order):
        raise ValueError("total_budget must be >= number of tasks")
    per_head_dim = total_budget if mode == "shared" else total_budget // len(order)

    if mode == "shared":
        heads: dict[str, HashHead] = {"shared": HashHead(total_budget)}
    else:
        heads = {name: HashHead(per_head_dim) for name in order}
    use_replay = bool(replay_ratio > 0 and mode == "shared")
    if mode != "shared":
        protect_mode = "none"

    encoded: dict[str, dict[str, list[tuple[list[int], int]]]] = {}
    for name in order:
        dim = total_budget if mode == "shared" else per_head_dim
        encoded[name] = {
            "train": encode_dataset(tasks[name]["train"], dim),
            "dev": encode_dataset(tasks[name]["dev"], dim),
        }
    protected = np.zeros(total_budget, dtype=bool) if (mode == "shared" and protect_mode == "freeze") else None
    anchor = None
    importance = None
    if mode == "shared" and protect_mode == "l2":
        importance = np.zeros(total_budget, dtype=np.float32)

    rng = random.Random(seed)
    seen: list[str] = []
    curve: list[dict[str, Any]] = []
    replay_raw: dict[str, list[tuple[Any, Any, int]]] = {}
    total_updates = 0
    for task_index, name in enumerate(order):
        if use_replay:
            m = int(round(replay_ratio * len(tasks[name]["train"])))
            for old in seen:
                if old in replay_raw:
                    continue
                pool = tasks[old]["train"]
                k = min(m, len(pool))
                idx = (random.Random(seed * 1009 + sum(map(ord, old))).sample(range(len(pool)), k)
                       if k else [])
                replay_raw[old] = [pool[i] for i in idx]
        seen.append(name)
        active = heads["shared"] if mode == "shared" else heads[name]
        for epoch in range(1, epochs + 1):
            train_rows = encoded[name]["train"]
            epoch_data = train_rows
            if use_replay and replay_raw:
                replay_encoded = []
                for raw_rows in replay_raw.values():
                    replay_encoded.extend(encode_dataset(raw_rows, total_budget))
                if fixed_update:
                    n_total = len(train_rows)
                    n_rep = min(len(replay_encoded), int(round(replay_ratio * n_total)))
                    rep_sample = rng.sample(replay_encoded, n_rep)
                    new_keep = n_total - n_rep
                    new_sample = rng.sample(train_rows, min(new_keep, len(train_rows)))
                    epoch_data = new_sample + rep_sample
                else:
                    epoch_data = epoch_data + replay_encoded
            total_updates += len(epoch_data)
            cur_lr = lr * (task_lr_decay ** task_index)
            train_epoch(active, epoch_data, rng, cur_lr, protected=protected,
                        anchor=anchor, importance=importance, protect_lambda=protect_lambda)
            accs: dict[str, float] = {}
            baccs: dict[str, float] = {}
            for t in seen:
                head = heads["shared"] if mode == "shared" else heads[t]
                ev = evaluate_head(head, encoded[t]["dev"])
                accs[t] = float(ev["acc"])
                baccs[t] = float(ev["bal_acc"])
            curve.append({"after": name, "epoch": epoch, "acc": accs, "bal_acc": baccs})
        # After the task is learned, protect its used feature slots / anchor
        if mode == "shared" and protect_mode != "none":
            if protect_mode == "freeze":
                for ids, _ in encoded[name]["train"]:
                    protected[np.asarray(ids, dtype=np.intp)] = True
            else:
                cur = heads["shared"]
                anchor = cur.W.copy()
                counts = np.zeros(total_budget, dtype=np.float32)
                for ids, _ in encoded[name]["train"]:
                    if ids:
                        np.add.at(counts, np.asarray(ids, dtype=np.intp), 1.0)
                counts /= max(1, len(encoded[name]["train"]))
                importance += counts

    final: dict[str, dict[str, Any]] = {}
    ref_acc: dict[str, float] = {}
    ref_bacc: dict[str, float] = {}
    for name in order:
        head = heads["shared"] if mode == "shared" else heads[name]
        final[name] = evaluate_head(head, encoded[name]["dev"])
        # Reference = performance right after the final epoch on this task.
        point = next(c for c in reversed(curve) if c["after"] == name)
        ref_acc[name] = point["acc"][name]
        ref_bacc[name] = point["bal_acc"][name]

    forgetting: dict[str, dict[str, float]] = {}
    for name in order:
        forgetting[name] = {
            "acc_ref_after_learning": ref_acc[name],
            "acc_final": final[name]["acc"],
            "acc_drop": ref_acc[name] - final[name]["acc"],
            "bal_acc_ref_after_learning": ref_bacc[name],
            "bal_acc_final": final[name]["bal_acc"],
            "bal_acc_drop": ref_bacc[name] - final[name]["bal_acc"],
        }

    replay_buffer_bytes = len(pickle.dumps(replay_raw, protocol=4)) if replay_raw else 0
    replay_buffer_rows = sum(len(v) for v in replay_raw.values())
    head_bytes = int(sum(h.nbytes() for h in heads.values()))
    protection_bytes = 0
    if protected is not None:
        protection_bytes = int(protected.nbytes)
    elif anchor is not None and importance is not None:
        protection_bytes = int(anchor.nbytes + importance.nbytes)
    return {
        "mode": mode,
        "total_budget_slots": total_budget,
        "per_head_dim": per_head_dim,
        "memory_bytes": head_bytes,
        "replay_ratio": float(replay_ratio) if use_replay else 0.0,
        "replay_buffer_rows": replay_buffer_rows,
        "replay_buffer_bytes": replay_buffer_bytes,
        "fixed_update": bool(fixed_update),
        "protect_mode": protect_mode,
        "protect_lambda": float(protect_lambda) if protect_mode == "l2" else 0.0,
        "task_lr_decay": float(task_lr_decay),
        "protection_bytes": protection_bytes,
        "total_memory_bytes": head_bytes + replay_buffer_bytes + protection_bytes,
        "total_updates": total_updates,
        "epochs": epochs,
        "lr": lr,
        "seed": seed,
        "order": order,
        "counts": {name: {"train": len(tasks[name]["train"]), "dev": len(tasks[name]["dev"])} for name in order},
        "final": final,
        "forgetting": forgetting,
        "curve": curve,
    }


def _adapter_logit(base: HashHead, delta: np.ndarray, delta_b: float, ids: list[int]) -> float:
    z = base.predict(ids)
    if ids:
        z += float(delta[np.asarray(ids, dtype=np.intp)].sum())
    return z + float(delta_b)


def _eval_adapter(base: HashHead, delta: np.ndarray, delta_b: float,
                  encoded: list[tuple[list[int], int]]) -> dict[str, float | int]:
    correct = tp = tn = fp = fn = 0
    for ids, y in encoded:
        pred = 1 if _adapter_logit(base, delta, delta_b, ids) > 0 else 0
        correct += int(pred == y)
        tp += int(pred == 1 and y == 1)
        tn += int(pred == 0 and y == 0)
        fp += int(pred == 1 and y == 0)
        fn += int(pred == 0 and y == 1)
    n = len(encoded)
    recalls = []
    if tp + fn:
        recalls.append(tp / (tp + fn))
    if tn + fp:
        recalls.append(tn / (tn + fp))
    return {"n": n, "acc": correct / max(1, n),
            "bal_acc": sum(recalls) / len(recalls) if recalls else 0.0,
            "confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn}}


def run_shared_base_adapters(tasks: dict[str, dict[str, list[tuple[Any, Any, int]]]],
                             order: list[str] | tuple[str, ...],
                             total_budget: int,
                             adapter_k: int = 512,
                             epochs: int = 3,
                             lr: float = 0.08,
                             seed: int = 42,
                             base_lr_ratio: float = 0.0,
                             replay_ratio: float = 0.0,
                             adapter_quant: str = "none",
                             base_quant: str = "none",
                             replay_old_adapters: bool = False) -> dict[str, Any]:
    """Freeze a shared base learned on order[0]; each later task gets a sparse
    top-k feature-slot residual adapter. Later adapters cannot overwrite old
    ones because the base is frozen and adapters are task-specific.
    base_lr_ratio > 0 unfreezes the shared base for later tasks with an
    update proportional to that ratio (using the combined logit gradient).
    Memory counts the serialized sparse adapter (k float32 weights + k uint32
    indices + float32 bias), not the dense temporary training vector.
    """
    order = list(order)
    if not order:
        raise ValueError("empty order")
    if total_budget < 1 or adapter_k < 0:
        raise ValueError("bad budget/adapter_k")
    if base_lr_ratio < 0:
        raise ValueError("base_lr_ratio must be >= 0")
    if replay_ratio < 0:
        raise ValueError("replay_ratio must be >= 0")
    if adapter_quant not in ("none", "fp16", "int8"):
        raise ValueError("adapter_quant must be none, fp16 or int8")
    if base_quant not in ("none", "fp16", "int8"):
        raise ValueError("base_quant must be none, fp16 or int8")
    dim = int(total_budget)
    encoded = {name: {"train": encode_dataset(tasks[name]["train"], dim),
                       "dev": encode_dataset(tasks[name]["dev"], dim)} for name in order}
    base = HashHead(dim)
    rng = random.Random(seed)
    curve: list[dict[str, Any]] = []
    seen: list[str] = []
    replay_raw: dict[str, list[tuple[Any, Any, int]]] = {}
    total_updates = 0
    # first task: shared base, no adapter
    first = order[0]
    seen.append(first)
    for epoch in range(1, epochs + 1):
        train_epoch(base, encoded[first]["train"], rng, lr)
        total_updates += len(encoded[first]["train"])
        ev = evaluate_head(base, encoded[first]["dev"])
        curve.append({"after": first, "epoch": epoch,
                      "acc": {first: float(ev["acc"])},
                      "bal_acc": {first: float(ev["bal_acc"])}})
    # each later task: sparse top-k residual adapter on the frozen base
    adapters: dict[str, dict[str, Any]] = {}
    for name in order[1:]:
        old_names = list(seen)
        if replay_ratio > 0:
            m = int(round(replay_ratio * len(tasks[name]["train"])))
            for old in old_names:
                if old in replay_raw:
                    continue
                pool = tasks[old]["train"]
                kbuf = min(m, len(pool))
                idx = (random.Random(seed * 1009 + sum(map(ord, old))).sample(range(len(pool)), kbuf)
                       if kbuf else [])
                replay_raw[old] = [pool[i] for i in idx]
        seen.append(name)
        counts = np.zeros(dim, dtype=np.float32)
        for ids, _ in encoded[name]["train"]:
            if ids:
                np.add.at(counts, np.asarray(ids, dtype=np.intp), 1.0)
        k = min(int(adapter_k), dim, int(np.count_nonzero(counts)))
        selected = np.argsort(-counts, kind="stable")[:k]
        mask = np.zeros(dim, dtype=bool)
        mask[selected] = True
        delta = np.zeros(dim, dtype=np.float32)
        delta_b = np.float32(0.0)
        for epoch in range(1, epochs + 1):
            epoch_rows: list[tuple[str, list[int], int]] = [(name, ids, y) for ids, y in encoded[name]["train"]]
            if replay_ratio > 0 and replay_raw:
                replay_enc = []
                for old, raw_rows in replay_raw.items():
                    replay_enc.extend((old, ids, y) for ids, y in encode_dataset(raw_rows, dim))
                n_total = len(encoded[name]["train"])
                n_rep = min(len(replay_enc), int(round(replay_ratio * n_total)))
                rep_sample = rng.sample(replay_enc, n_rep)
                new_keep = n_total - n_rep
                new_idx = rng.sample(range(n_total), min(new_keep, n_total))
                epoch_rows = [(name, encoded[name]["train"][i][0], encoded[name]["train"][i][1])
                              for i in new_idx] + rep_sample
            rng.shuffle(epoch_rows)
            total_updates += len(epoch_rows)
            for src, ids, y in epoch_rows:
                if src == name:
                    g = np.float32(_sigmoid(_adapter_logit(base, delta, delta_b, ids)) - int(y))
                    if ids:
                        arr = np.asarray(ids, dtype=np.intp)
                        arr = arr[mask[arr]]
                        if len(arr) and g != 0.0:
                            delta[arr] -= np.float32(lr) * g
                    delta_b -= np.float32(lr) * g
                    if base_lr_ratio > 0 and g != 0.0:
                        if ids:
                            arr = np.asarray(ids, dtype=np.intp)
                            base.W[arr] -= np.float32(lr * base_lr_ratio) * g
                        base.b -= np.float32(lr * base_lr_ratio) * g
                else:
                    # Replay rows update the shared base (if unfrozen) and,
                    # optionally, the replayed old task's own adapter.
                    old_ad = adapters.get(src)
                    logit = (_adapter_logit(base, old_ad["delta"], old_ad["delta_b"], ids)
                             if old_ad is not None else base.predict(ids))
                    g_old = np.float32(_sigmoid(logit) - int(y))
                    if replay_old_adapters and old_ad is not None and g_old != 0.0:
                        if ids:
                            arr = np.asarray(ids, dtype=np.intp)
                            arr = arr[old_ad["mask"][arr]]
                            if len(arr):
                                old_ad["delta"][arr] -= np.float32(lr) * g_old
                        old_ad["delta_b"] -= np.float32(lr) * g_old
                        logit = _adapter_logit(base, old_ad["delta"], old_ad["delta_b"], ids)
                        g_old = np.float32(_sigmoid(logit) - int(y))
                    if base_lr_ratio > 0:
                        if ids and g_old != 0.0:
                            arr = np.asarray(ids, dtype=np.intp)
                            base.W[arr] -= np.float32(lr * base_lr_ratio) * g_old
                        base.b -= np.float32(lr * base_lr_ratio) * g_old
            accs: dict[str, float] = {}
            baccs: dict[str, float] = {}
            for t in seen:
                if t == first:
                    ev = evaluate_head(base, encoded[t]["dev"])
                elif t == name:
                    ev = _eval_adapter(base, delta, delta_b, encoded[t]["dev"])
                else:
                    ad = adapters[t]
                    ev = _eval_adapter(base, ad["delta"], ad["delta_b"], encoded[t]["dev"])
                accs[t] = float(ev["acc"]); baccs[t] = float(ev["bal_acc"])
            curve.append({"after": name, "epoch": epoch, "acc": accs, "bal_acc": baccs})
        adapters[name] = {"delta": delta, "delta_b": delta_b,
                          "selected": selected, "k": k, "mask": mask}
    final_unquantized: dict[str, dict[str, Any]] = {}
    for name in order:
        if name == first:
            final_unquantized[name] = evaluate_head(base, encoded[name]["dev"])
        else:
            ad = adapters[name]
            final_unquantized[name] = _eval_adapter(base, ad["delta"], ad["delta_b"], encoded[name]["dev"])
    if base_quant == "fp16":
        base_eval = HashHead(dim)
        base_eval.W = base.W.astype(np.float16).astype(np.float32)
        base_eval.b = base.b
    elif base_quant == "int8":
        base_eval = HashHead(dim)
        scale = float(np.max(np.abs(base.W))) / 127.0
        if scale <= 0:
            scale = 1.0
        q = np.clip(np.rint(base.W / scale), -127, 127).astype(np.int8)
        base_eval.W = (q.astype(np.float32) * scale)
        base_eval.b = base.b
    else:
        base_eval = base
    if adapter_quant != "none" or base_quant != "none":
        final: dict[str, dict[str, Any]] = {}
        for name in order:
            if name == first:
                final[name] = evaluate_head(base_eval, encoded[name]["dev"])
            else:
                ad = adapters[name]
                if adapter_quant == "fp16":
                    dq = ad["delta"].astype(np.float16).astype(np.float32)
                elif adapter_quant == "int8":
                    ascale = float(np.max(np.abs(ad["delta"]))) / 127.0
                    if ascale <= 0:
                        ascale = 1.0
                    aq = np.clip(np.rint(ad["delta"] / ascale), -127, 127).astype(np.int8)
                    dq = (aq.astype(np.float32) * ascale)
                else:
                    dq = ad["delta"]
                final[name] = _eval_adapter(base_eval, dq, ad["delta_b"], encoded[name]["dev"])
    else:
        final = final_unquantized
    forgetting = {}
    for name in order:
        point = next(c for c in reversed(curve) if c["after"] == name)
        ref_acc = point["acc"][name]
        ref_bacc = point["bal_acc"][name]
        forgetting[name] = {
            "acc_ref_after_learning": float(ref_acc),
            "acc_final": float(final[name]["acc"]),
            "acc_drop": float(ref_acc - final[name]["acc"]),
            "bal_acc_ref_after_learning": float(ref_bacc),
            "bal_acc_final": float(final[name]["bal_acc"]),
            "bal_acc_drop": float(ref_bacc - final[name]["bal_acc"]),
        }
    # sparse serialized adapter bytes (bias stays float32)
    if adapter_quant == "fp16":
        index_bytes = 2 if dim <= 65536 else 4
        adapter_bytes = sum(int(2 * ad["k"] + index_bytes * ad["k"] + 4) for ad in adapters.values())
    elif adapter_quant == "int8":
        index_bytes = 2 if dim <= 65536 else 4
        # int8 weights + index + float32 scale + float32 bias
        adapter_bytes = sum(int(ad["k"] + index_bytes * ad["k"] + 8) for ad in adapters.values())
    else:
        adapter_bytes = sum(int(4 * ad["k"] + 4 * ad["k"] + 4) for ad in adapters.values())
    replay_buffer_bytes = len(pickle.dumps(replay_raw, protocol=4)) if replay_raw else 0
    replay_buffer_rows = sum(len(v) for v in replay_raw.values())
    if base_quant == "fp16":
        base_bytes = int(2 * dim + 4)
    elif base_quant == "int8":
        base_bytes = int(dim + 8)  # int8 weights + float32 scale + float32 bias
    else:
        base_bytes = base.nbytes()
    memory_bytes = base_bytes + adapter_bytes
    return {
        "mode": "shared_base_adapters",
        "total_budget_slots": dim,
        "per_head_dim": dim,
        "adapter_k": int(adapter_k),
        "adapter_bytes": adapter_bytes,
        "adapter_quant": adapter_quant,
        "base_quant": base_quant,
        "base_bytes": base_bytes,
        "base_lr_ratio": float(base_lr_ratio),
        "replay_ratio": float(replay_ratio),
        "replay_old_adapters": bool(replay_old_adapters),
        "replay_buffer_rows": replay_buffer_rows,
        "replay_buffer_bytes": replay_buffer_bytes,
        "total_updates": total_updates,
        "memory_bytes": memory_bytes,
        "total_memory_bytes": memory_bytes + replay_buffer_bytes,
        "epochs": epochs, "lr": lr, "seed": seed, "order": order,
        "counts": {name: {"train": len(tasks[name]["train"]), "dev": len(tasks[name]["dev"])} for name in order},
        "final": final, "final_unquantized": final_unquantized,
        "forgetting": forgetting, "curve": curve,
        "adapters": {name: {"k": ad["k"]} for name, ad in adapters.items()},
    }
