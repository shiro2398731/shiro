"""Tests for the internal shared-capacity / forgetting primitives."""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import (  # noqa: E402
    HashHead, evaluate_head, feature_ids, run_sequential, run_shared_base_adapters,
)
from src.L5_cognition.bucket_adapters import run_shared_base_bucket_adapters  # noqa: E402


def test_feature_ids_deterministic_and_bounded():
    a = feature_ids("我喜欢读书", "我爱看书", 128)
    b = feature_ids("我喜欢读书", "我爱看书", 128)
    assert a == b and a and all(0 <= i < 128 for i in a)
    assert len(a) == len(set(a))
    print("       feature_ids deterministic/unique/in-range")


def test_head_learns_separable_small_task():
    rows = [("很好很好", "", 1)] * 25 + [("很差很差", "", 0)] * 25
    head = HashHead(64)
    enc = [(feature_ids(a, b, 64), y) for a, b, y in rows]
    before = evaluate_head(head, enc)["acc"]
    # a few direct updates on the repeated examples
    for _ in range(8):
        for ids, y in enc:
            head.update(ids, y, 0.2)
    after = evaluate_head(head, enc)["acc"]
    assert after > before and after >= 0.95, (before, after)
    print("       head learns separable tiny task", before, "->", after)


def test_dedicated_old_task_has_zero_drop_and_memory_equal_budget():
    A = [("红色", "", 1)] * 10 + [("绿色", "", 0)] * 10
    B = [("夏天", "", 1)] * 10 + [("冬天", "", 0)] * 10
    tasks = {"A": {"train": A, "dev": A}, "B": {"train": B, "dev": B}}
    s = run_sequential(tasks, ["A", "B"], 600, mode="shared", epochs=2, lr=0.1)
    d = run_sequential(tasks, ["A", "B"], 600, mode="dedicated", epochs=2, lr=0.1)
    assert s["memory_bytes"] == 4 * 600 + 4
    assert d["memory_bytes"] == 2 * (4 * 300 + 4)
    # dedicated heads are independent: old task accuracy after B's epochs equals after A
    assert d["forgetting"]["A"]["acc_drop"] == 0.0
    assert len(d["curve"]) == 4 and d["curve"][-1]["after"] == "B"
    assert "A" in d["curve"][-1]["acc"] and "B" in d["curve"][-1]["acc"]
    print("       dedicated memory/drop/curve checks", s["memory_bytes"], d["memory_bytes"])


def test_replay_buffer_accounting_and_extra_updates():
    A = [("红色", "", 1)] * 10 + [("绿色", "", 0)] * 10
    B = [("夏天", "", 1)] * 10 + [("冬天", "", 0)] * 10
    tasks = {"A": {"train": A, "dev": A}, "B": {"train": B, "dev": B}}
    base = run_sequential(tasks, ["A", "B"], 600, mode="shared", epochs=2, lr=0.1)
    rep = run_sequential(tasks, ["A", "B"], 600, mode="shared", epochs=2, lr=0.1, replay_ratio=0.5)
    assert rep["replay_buffer_rows"] > 0
    assert rep["replay_buffer_bytes"] > 0
    assert rep["total_memory_bytes"] == rep["memory_bytes"] + rep["replay_buffer_bytes"]
    assert rep["total_updates"] > base["total_updates"]
    assert base["replay_buffer_rows"] == 0 and base["total_memory_bytes"] == base["memory_bytes"]
    print("       replay accounting", rep["replay_buffer_rows"], rep["replay_buffer_bytes"],
          rep["total_updates"], "vs", base["total_updates"])


def test_fixed_update_replay_and_protection_accounting():
    A = [("红色", "", 1), ("蓝色", "", 1), ("绿色", "", 0), ("黄色", "", 0)] * 5
    B = [("夏天", "", 1), ("春天", "", 1), ("冬天", "", 0), ("秋天", "", 0)] * 5
    tasks = {"A": {"train": A, "dev": A}, "B": {"train": B, "dev": B}}
    base = run_sequential(tasks, ["A", "B"], 600, mode="shared", epochs=2, lr=0.1)
    fixed = run_sequential(tasks, ["A", "B"], 600, mode="shared", epochs=2, lr=0.1,
                           replay_ratio=0.5, fixed_update=True)
    assert fixed["total_updates"] == base["total_updates"]
    assert fixed["replay_buffer_rows"] > 0
    assert fixed["fixed_update"] is True
    fr = run_sequential(tasks, ["A", "B"], 600, mode="shared", epochs=1, lr=0.1, protect_mode="freeze")
    l2 = run_sequential(tasks, ["A", "B"], 600, mode="shared", epochs=1, lr=0.1, protect_mode="l2", protect_lambda=1.0)
    assert fr["protect_mode"] == "freeze" and fr["protection_bytes"] == 600
    assert l2["protect_mode"] == "l2" and l2["protection_bytes"] == 2 * 4 * 600
    assert fr["total_memory_bytes"] == fr["memory_bytes"] + fr["protection_bytes"]
    print("       fixed-update/protection accounting", fixed["total_updates"],
          fr["protection_bytes"], l2["protection_bytes"])


def test_shared_base_adapters_memory_and_zero_forgetting():
    A = [("红色", "", 1), ("蓝色", "", 1), ("绿色", "", 0), ("黄色", "", 0)] * 5
    B = [("夏天", "", 1), ("春天", "", 1), ("冬天", "", 0), ("秋天", "", 0)] * 5
    tasks = {"A": {"train": A, "dev": A}, "B": {"train": B, "dev": B}}
    r = run_shared_base_adapters(tasks, ["A", "B"], 600, adapter_k=10, epochs=2, lr=0.1)
    assert r["mode"] == "shared_base_adapters"
    assert r["adapter_bytes"] > 0 and r["total_memory_bytes"] == r["memory_bytes"]
    assert r["forgetting"]["A"]["acc_drop"] == 0.0
    assert r["forgetting"]["B"]["acc_drop"] == 0.0
    assert r["final"]["A"]["acc"] == 1.0 and r["final"]["B"]["acc"] == 1.0
    assert len(r["curve"]) == 4 and r["curve"][-1]["after"] == "B"
    print("       shared-base adapter accounting", r["memory_bytes"], r["adapter_bytes"])
    q = run_shared_base_adapters(tasks, ["A", "B"], 600, adapter_k=10, epochs=2, lr=0.1,
                                 adapter_quant="fp16")
    assert q["adapter_quant"] == "fp16"
    assert q["adapter_bytes"] == 2 * 10 + 2 * 10 + 4
    assert q["final"]["B"]["acc"] == 1.0
    assert q["total_memory_bytes"] < r["total_memory_bytes"]
    print("       fp16 adapter bytes", q["adapter_bytes"], "vs fp32", r["adapter_bytes"])
    bq = run_shared_base_adapters(tasks, ["A", "B"], 600, adapter_k=10, epochs=2, lr=0.1,
                                  adapter_quant="fp16", base_quant="fp16")
    assert bq["base_quant"] == "fp16"
    assert bq["base_bytes"] == 2 * 600 + 4
    assert bq["memory_bytes"] == bq["base_bytes"] + bq["adapter_bytes"]
    assert bq["final"]["A"]["acc"] == 1.0 and bq["final"]["B"]["acc"] == 1.0
    print("       fp16 base bytes", bq["base_bytes"], "total", bq["memory_bytes"])
    iq = run_shared_base_adapters(tasks, ["A", "B"], 600, adapter_k=10, epochs=2, lr=0.1,
                                  adapter_quant="int8", base_quant="int8")
    assert iq["base_quant"] == "int8" and iq["adapter_quant"] == "int8"
    assert iq["base_bytes"] == 600 + 8
    assert iq["adapter_bytes"] == 10 + 2 * 10 + 8
    assert iq["final"]["A"]["acc"] == 1.0 and iq["final"]["B"]["acc"] == 1.0
    print("       int8 base+adapter bytes", iq["base_bytes"], iq["adapter_bytes"])


def test_partial_base_update_records_drop_fields():
    A = [("红色", "", 1), ("蓝色", "", 1), ("绿色", "", 0), ("黄色", "", 0)] * 5
    B = [("夏天", "", 1), ("春天", "", 1), ("冬天", "", 0), ("秋天", "", 0)] * 5
    tasks = {"A": {"train": A, "dev": A}, "B": {"train": B, "dev": B}}
    r = run_shared_base_adapters(tasks, ["A", "B"], 600, adapter_k=10, epochs=2, lr=0.1,
                                 base_lr_ratio=0.25)
    assert r["base_lr_ratio"] == 0.25
    for t in ("A", "B"):
        assert "acc_drop" in r["forgetting"][t] and "bal_acc_drop" in r["forgetting"][t]
    print("       partial-base drop fields", r["forgetting"])


def test_hashed_bucket_adapter_learns_and_accounts_bytes():
    A = [("红色", "", 1), ("蓝色", "", 1), ("绿色", "", 0), ("黄色", "", 0)] * 5
    B = [("夏天", "", 1), ("春天", "", 1), ("冬天", "", 0), ("秋天", "", 0)] * 5
    tasks = {"A": {"train": A, "dev": A}, "B": {"train": B, "dev": B}}
    r = run_shared_base_bucket_adapters(tasks, ["A", "B"], 600, adapter_m=16, epochs=2, lr=0.1,
                                        adapter_quant="fp16", base_quant="fp16")
    assert r["mode"] == "shared_base_bucket_adapters"
    assert r["final"]["A"]["acc"] == 1.0 and r["final"]["B"]["acc"] == 1.0
    assert r["adapter_bytes"] == 2 * 16 + 4
    assert r["memory_bytes"] == r["base_bytes"] + r["adapter_bytes"]
    assert r["forgetting"]["B"]["acc_drop"] <= 0.1
    print("       bucket adapter bytes", r["adapter_bytes"], "total", r["memory_bytes"])


def test_adapter_replay_keeps_epoch_update_budget_and_accounts_buffer():
    A = [("红色", "", 1), ("蓝色", "", 1), ("绿色", "", 0), ("黄色", "", 0)] * 5
    B = [("夏天", "", 1), ("春天", "", 1), ("冬天", "", 0), ("秋天", "", 0)] * 5
    tasks = {"A": {"train": A, "dev": A}, "B": {"train": B, "dev": B}}
    base = run_shared_base_adapters(tasks, ["A", "B"], 600, adapter_k=10, epochs=2, lr=0.1,
                                    base_lr_ratio=0.1)
    rep = run_shared_base_adapters(tasks, ["A", "B"], 600, adapter_k=10, epochs=2, lr=0.1,
                                   base_lr_ratio=0.1, replay_ratio=0.5)
    assert rep["replay_buffer_rows"] > 0
    assert rep["total_updates"] == base["total_updates"]
    assert rep["total_memory_bytes"] == rep["memory_bytes"] + rep["replay_buffer_bytes"]
    rep2 = run_shared_base_adapters(tasks, ["A", "B"], 600, adapter_k=10, epochs=2, lr=0.1,
                                    base_lr_ratio=0.1, replay_ratio=0.5, replay_old_adapters=True)
    assert rep2["replay_old_adapters"] is True and rep2["total_updates"] == base["total_updates"]
    print("       adapter replay accounting", rep["total_updates"], rep["replay_buffer_rows"])


if __name__ == "__main__":
    test_feature_ids_deterministic_and_bounded()
    test_head_learns_separable_small_task()
    test_dedicated_old_task_has_zero_drop_and_memory_equal_budget()
    test_replay_buffer_accounting_and_extra_updates()
    test_fixed_update_replay_and_protection_accounting()
    test_shared_base_adapters_memory_and_zero_forgetting()
    test_partial_base_update_records_drop_fields()
    test_hashed_bucket_adapter_learns_and_accounts_bytes()
    test_adapter_replay_keeps_epoch_update_budget_and_accounts_buffer()
    print("\n9/9 passed")
