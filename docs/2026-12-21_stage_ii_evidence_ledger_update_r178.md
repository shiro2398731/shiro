# 阶段II·第178轮 S2-175：证据台账同步care_alternate_safe_probe负面——交替几乎不触发/仍负面/不是解法；grounded docs10→11、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs10→11（加grounded_care_alternate_safe_probe.md）；summary追加care_alternate_safe_probe mostly inert/negative：默认起点==distress_first；F=.70 fresh100仅2.53 safe_probe（旧0/无照看74.02），harms25.61（旧26.01/无照看13.87）、novelty15.00（旧14.96/无照看16.62）、高F2.07/unmet.155反而比旧.70/.03缓解更差；不是解法。测试断言docs=11、新文档、summary含care_alternate_safe_probe与mostly inert/negative。总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅short_loop/goal_guard。

## 校验/审计

- 台账预期ok、entries=12；台账2组测试通过；反例检测不变。
- P2审计12:45:15：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.55GB、C盘free21.07GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推本地提交`b1045aa`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
