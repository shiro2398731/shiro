# 阶段II·第176轮 S2-173：证据台账同步graded_probability——硬悬崖→连续平滑取舍、100seed正式验证、端点等价/no free optimum；grounded docs8→10、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs8→10（加grounded_care_graded_access.md、graded_care_100seed_validation.md）；summary追加graded_probability：distress episodes按care概率seek_care（独立care_rng）；care0=无照看、care1=distress_first端点一致；S2-172正式100seed单调连续取舍（默认nov16.626→14.99、harms14.76→26.08、safe69.09→0、cares0→107.17；F.70高F11.05→.70/unmet.649→.03降、harms13.87→26.01升；.49/.50无崖|Δharms|<1/|Δnov|<.2/|Δcares|<10）；仍**no free optimum/design smoothing only, not real dose-response/attachment or her behavior**。测试断言docs=10、两新文档、summary含graded_probability/no free optimum；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅short_loop/goal_guard。

## 校验/审计

- 台账预期ok、entries=12；台账2组测试通过；反例检测不变。
- P2审计12:41:35：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.46GB、C盘free21.14GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
