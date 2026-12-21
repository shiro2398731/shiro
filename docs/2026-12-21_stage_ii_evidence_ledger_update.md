# 阶段II·第151轮 S2-148：证据台账更新——纳入safe价值边界/valueaware/mix回退，新增1条mixed_or_limited（10条：5 fresh100、3 mixed、2工程）

> 只读登记/校验更新；不改活P2/无LLM。更新`docs/stage_ii_evidence_ledger.json`与`tests/test_stage_ii_evidence_ledger.py`（要求entries≥10、mixed_or_limited≥3），并校验路径/状态/scope一致。

## 更新内容

- `integrated_adaptive_caution`主线程的tests/docs扩展：纳入S2-139~147的safe替代价值边界/自适应谨慎+价值感知mix/锁死/危险稳健性全部文档与测试。
- 新增条目 **`safe_value_aware_caution_fallback`（isolated_toy，mixed_or_limited）**：
  - tests：test_safe_value_validation.py、test_mix_validation.py、test_safe_switch_validation.py、test_danger_robustness_validation.py、test_integrated_safety_exploration.py。
  - docs：从safe_alternative_value_boundary.md到danger_robustness_100seed_validation.md共9篇。
  - summary：safe替代价值决定自适应谨慎的新奇净收益（低值损、高值赚，fresh100复现）；全休息valueaware在低值后永久锁死、低/高危两端崩坏；定期/高好奇复测mix能在低→高重新学到并温和增新奇/很小伤害代价，但高→低、低/高危多为≈recover小取舍，不是明显胜出。仅玩具。
- 台账现为10条：**fresh100_replicated 5条、mixed_or_limited 3条、engineering_verified 2条**；live_integrated仍仅short_loop_research/goal_guard_research。反例测试仍能抓unknown_status、missing_doc、把隔离候选谎标live。

## 为什么重要

- 近几轮从“adaptive谨慎三过门很强/新奇反升”到“safe价值低时新奇大损”“全休息锁死/两端崩”“mix只温和/有代价”，说明**同一个候选的结论必须连同替代行为价值、环境变化和指标权重一起报告**；台账把这类条件性写清楚，防止以后只引用早期好看的默认参数结论。
- 仍没有真实用户输入窗口验证或活体迁移证据；all isolated_toy合成证据，不能代表她本人；工程护栏条目仅指P2维护修复/守卫。

## P2审计（12:01:08）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.86GB、C盘free19.76GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
