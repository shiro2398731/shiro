# 阶段II·第155轮 S2-152：证据台账再次更新——纳入period/need-probe敏感性、激活边界和100seed取舍曲线（仍10条：5 fresh100、3 mixed、2工程）

> 只读登记/校验更新；不改活P2/无LLM。更新`docs/stage_ii_evidence_ledger.json`与`tests/test_stage_ii_evidence_ledger.py`，将S2-149~151的3篇文档和`test_need_probe_validation.py`加入`integrated_adaptive_caution`与`safe_value_aware_caution_fallback`两条目，并在测试中锁定收录。

## 更新内容

- `integrated_adaptive_caution`：tests+`tests/test_need_probe_validation.py`（共10个测试文件）；docs+`mix_probe_period_sweep.md`、`mix_need_probe_activation.md`、`need_probe_100seed_validation.md`（共17篇）。
- `safe_value_aware_caution_fallback`（mixed_or_limited）：tests+`test_need_probe_validation.py`（6个）；docs+同样3篇（12篇）；summary更新：probe period/curiosity阈值扫描显示——period3/高阈值.78-.95下好奇条款惰性（被周期safe掩盖），period5/8+低阈值.4-.7时激活能压unmet但少新奇；复测越稀/阈值越高→更多新奇但伤害/unmet升高（period8 ct.9 unmet5.32爆炸）；fresh100代表组合取舍曲线复现（recover10.683；p3c85 11.131/harms+0.60；p8c6 11.555/harms+2.34；p8c9 12.278/unmet5.32）。仍玩具、非明显最优。
- 总条目数仍10：fresh100_replicated5、mixed_or_limited3、engineering_verified2；live_integrated仍仅short_loop_research/goal_guard_research；校验`ok=true/errors=[]`，反例测试通过。

## 意义

- 最近发现提醒：同一个“高好奇强制safe”条款，在period3/.78-.95的网格里完全看不到作用，但把周期拉长、阈值放低会被激活——**结论必须写清网格/条件**；本台账已把这一条件性写进mixed条目，避免以后只引用“惰性”或只引用“小增新奇”的单面结论。
- 仍无真实用户输入窗口验证或活体迁移证据；全部isolated_toy是合成玩具；未接活P2/未调LLM；archive/备份保留。

## P2审计（12:04:52）

- `ok=true`、critical/warnings=[]；WS0.16GB、OS可用20.88GB、C盘free19.70GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
