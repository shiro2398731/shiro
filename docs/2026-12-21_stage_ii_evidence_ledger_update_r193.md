# 阶段II·第193轮 S2-191：证据台账同步severe阈值扫描——默认保费单调降/有痛苦时.65保缓解更省/.70+漏真痛苦；grounded docs16→18、tests3→4、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs16→18（加severe_graded_threshold_sweep.md、severe_threshold_100seed_validation.md）；tests加入test_severe_threshold_validation.py（3→4）；summary追加SEVERE THRESHOLD SWEEP（fresh100）：阈值.60/.65/.70/.75默认harms18.15→17.54→16.41→16.14、cares31.31→26.74→15.07→12.83、rests147.32→140.09→124.28→121.21降；nov16.196→16.261→16.410→16.428、safe47.27→50.93→58.37→60.35升；高F.24/unmet.002不变。F.70 .65弱支配.60（高F1.27 vs1.28/unmet.096 vs.097；harms16.84 vs17.50/rests138.73 vs146.55/cares27.67 vs32.49/nov16.265 vs16.195/safe54.47 vs50.55）；.70/.75失缓解（高F2.62/8.26，unmet.162/.474）。F.90 .60/.65保缓解（高F4.49/4.92，unmet.491/.485），.70/.75高F8.97/8.91；.65用高F+.43换更低harms/rests/cares更高nov/safe。No universal sweet spot/阈值近真实恐惧漏真痛苦；纯玩具/非真实照看依恋她证据。测试断言docs=18/tests4/新文档/summary含SEVERE THRESHOLD SWEEP与No universal sweet spot；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:13:22）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.64GB、C盘free20.49GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`efc5ff1`/`cb161b1`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
