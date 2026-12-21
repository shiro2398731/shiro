# 阶段II·第199轮 S2-197：证据台账同步soft severe低/高危边界——默认少白付无缓解仍非免费；F=.70低/高危g1低保费部分缓解、g3≈硬severe缓解但成本更优；grounded docs20→22/tests5→6、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs20→22（加severe_soft_danger_sweep.md、severe_soft_danger_100seed_validation.md）；tests加入test_severe_soft_danger_validation.py（5→6）；summary追加SOFT DANGER BOUNDARY fresh100：默认起点g1无缓解且保费小于硬severe（低.2 harms11.49 vs硬12.04/cares4.60 vs9.93/safe15.61 vs8.60/nov18.951≈18.997；高.7 harms19.10 vs21.13/cares21.47 vs40.32/safe78.57 vs69.47/nov15.135>14.726），但仍高于无照看（低harms+0.49/safe−5.7；高harms+2.58/safe−10.5）→非免费。F=.70低危：g1高F8.63→4.10/unmet.503→.271（harms+0.74/safe21.77≈无照看75%）；g3高F1.26/unmet.101≈硬.61/.054但harms11.19<11.50/safe18.03>14.35/cares8.20<10.92。F=.70高危：g1高F13.42→5.83/unmet.784→.380（harms+2.90/safe81.18）；g3高F2.62/unmet.187≈硬2.06/.144但harms19.69<20.55/nov14.920>14.757/safe74.87>71.24/cares35.16<42.11/rests75.70<81.52。方向100seed复现；仍无免费最优、构造玩具/非真实照看依恋她证据。测试断言docs=22/tests6/新docs/summary含SOFT DANGER BOUNDARY与still no free optimum；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:25:26）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.27GB（17.46→17.27小幅波动、仍低于早先但尚充足）、C盘free20.11GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`3ce3d65`/`fbc874c`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
