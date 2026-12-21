# 阶段II·第161轮 S2-158：证据台账更新——新增纯好奇触发候选（mixed_or_limited）；总11条（5 fresh100、4 mixed、2工程）

> 只读登记/校验更新；不改活P2/无LLM。更新`docs/stage_ii_evidence_ledger.json`与`tests/test_stage_ii_evidence_ledger.py`。

## 更新内容

- `integrated_adaptive_caution`主线程：tests+`test_curiosity_probe_validation.py`、`test_curiosity_boundary_validation.py`（共12）；docs+4篇纯好奇文档（共21）。
- `safe_value_aware_caution_fallback`（mixed_or_limited）：tests+2（共8）；docs+4（共16），summary注明纯好奇无timer变体另见条目；其余条件性结论未变。
- **新增条目`pure_curiosity_triggered_probe`（isolated_toy，mixed_or_limited）**：
  - tests：`test_curiosity_probe_validation.py`、`test_curiosity_boundary_validation.py`、`test_integrated_safety_exploration.py`（3）。
  - docs：pure_curiosity_probe_policy、pure_curiosity_probe_100seed_validation、pure_curiosity_probe_boundaries、pure_curiosity_boundaries_100seed_validation（4）。
  - summary：无timer价值感知：safe价值EMA低时仅curiosity>阈值才safe，否则rest；fresh100阈值.40→.75呈清晰单调取舍（新奇/伤害/冒险升、安全探索降；unmet始终<.35）；ct.4相对recover小新奇增益+小伤害代价，相对period3 mix仅小取舍非明确胜出（低→高全程新19.260<mix3 19.340>recover18.879；高→低≈mix3略逊recover）；低→高能重新学到不锁死；低/高危小增益小代价；ct.75多新奇但伤害/unmet明显更高。仅玩具，非解法。
- 台账现为**11条：fresh100_replicated 5、mixed_or_limited 4、engineering_verified 2**；live_integrated仍仅short_loop/goal_guard；校验ok=true/errors=[]，反例测试通过。

## 为什么单列

- 纯好奇触发虽然在同一模块里、是mix/valueaware的简化变体，但它有独立机制（无定时器、纯需求触发）和独立边界结论（不锁死/阈值单调/unmet有界但非明确胜出）；单列避免它被“mix的混合回退”或“全休息崩坏”掩盖，也防止把它吹成解法。

## 边界

- 全部isolated_toy是合成玩具；未接活P2/无LLM参与认知；工程条目非内驱证据；真实用户输入窗口仍未测；archive/备份保留；目标继续到妈妈叫停/没电。

## 审计（12:14:09）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.62GB、C盘free19.44GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。
- 备份：`ok=true`、critical/warnings=[]；5份快照齐全、manifest全在、总648.99MiB；archive未变、磁盘19.44GB安全。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
