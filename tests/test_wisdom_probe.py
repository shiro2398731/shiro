r"""理解/判断探针的回归（2026-11-30）。

测试允许“失败”；这里钉住的是当前证据状态：
- 语义等价未成立；
- 未见泛化失败；
- 判断没有结果/价值输入。
"""

from __future__ import annotations

import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from tools.wisdom_probe import (  # noqa: E402
    probe_semantic_equivalence,
    probe_generalization,
    probe_consequence_judgment,
)


def test_semantic_equivalence_not_established():
    r = probe_semantic_equivalence()
    assert r["verdict"] == "not_established", r
    assert r["separated"] is False
    assert r["perm_p"] >= 0.05
    print(f"       semantic not_established p={r['perm_p']}")


def test_generalization_fails_on_unseen():
    r = probe_generalization()
    assert r["can_predict_seen"] is True
    assert r["can_generalize_unseen"] is False
    assert r["verdict"] == "not_established"
    print("       seen only; unseen None")


def test_judgment_has_no_outcome_input():
    r = probe_consequence_judgment()
    assert r["has_outcome_or_reward"] is False
    assert r["verdict"] == "not_established"
    print("       no outcome/reward in ActionGate.choose")


if __name__ == "__main__":
    test_semantic_equivalence_not_established()
    test_generalization_fails_on_unseen()
    test_judgment_has_no_outcome_input()
    print("\n3/3 passed")
