# 阶段II·第190轮 S2-187：证据台账同步severe_graded危险边界的100seed正式验证——F=.70三档≈旧缓解成本远低；默认三档无缓解只付小保费（NOT free、非解法）；grounded docs15→16/tests+1、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs15→16（加severe_graded_danger_100seed_validation.md）；tests加入test_severe_care_danger_validation.py（2→3）；summary追加S2-186 100新seed：初始F=.70时severe.8低/中/高危≈或胜旧graded缓解且成本远低（高F.61/1.28/2.06 vs旧1.09/1.67/2.08 vs无照看8.63/11.05/13.42；unmet.054/.097/.144 vs旧.085/.133/.174；harms11.50/17.50/20.55 vs旧12.51/25.58/37.10；nov18.913/16.195/14.757 vs旧18.902/15.021/11.638；safe14.35/50.55/71.24 vs旧1.06/2.26/3.62；cares10.92/32.49/42.11 vs旧26.59/107.61/175.28）；默认起点各危险度无高F/unmet缓解、只付小保费（harms+1.04/+3.39/+4.61；safe21.31→8.60/69.09→47.27/89.06→69.47；rests增；低危.2 novelty+0.055）→明显更好的高痛苦玩具折中但NOT free/非解法、低危保费温和；仍构造玩具/非真实照看依恋剂量或她证据。测试断言docs=16/tests3/新文档存在/summary含S2-186与small no-relief premium；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:06:49）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.46GB、C盘free20.63GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 备份审计：`ok=true`、critical/warnings=[]；5快照齐全、manifest全在、总648.99MiB；archive未变、磁盘20.63GB安全。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
