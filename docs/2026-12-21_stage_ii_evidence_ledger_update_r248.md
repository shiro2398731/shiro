# 阶段II·第248轮 S2-247：证据台账同步照看可靠性尾救（100seed修正版）——F=.70 g3 care1.0 max9→5/均值.94→.53非40seed max2/.17；F=.90 g5+care1.0 max8不变只均值→2.67/p90→4；深疲劳max8→5饱和；只有hard care1.0清到0/2/2；care1.0是情境依赖部分尾救；grounded docs48→50/tests16→17、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs48→50（加care_reliability_residual_tail.md、care_reliability_100seed_validation.md）；tests加入test_severe_care_reliability_validation.py（16→17）；summary追加CARE-RELIABILITY TAIL RESCUE—PARTIAL, 100-SEED CORRECTED（S2-245 40seed + S2-246 fresh100；care .8/.9/.95/1.0 on hard/g3/g5 with postcare30+harm30）：F=.70 g3 care .8→1.0高F均值.94→.72→.61→.53、p903→2、**max9→7→7→5（非40seed max7→2/.17）**、cares3.82→4.14(+.32)、harms9.48≈、rests235.0→235.9；g5 care.8仍优于g3 care1.0（高F.29/max2 cares4.34 vs .53/max5 cares4.14）；hard/g5 care1.0 F=.70清至高F0/max0（cares5.19→5.48/4.34→4.57）。F=.90 g5 care1.0均值4.15→2.67/p908→4但**max仍8（40seed max4未复现）**、cares6.02→6.46、harms9.35→9.44；g3 care1.0均值4.98→3.95/p90/max8仍；hard care1.0均值2.94→2.00/p904→2/max6→2（cares7.04→7.44、harms9.33→9.51）。深疲劳E=.15 care≥.9把g3/g5 max8→5后饱和（max5仍留；均值g3 3.74→3.53、g5 3.32→3.08，cares+.30~.36）；只有hard care1.0 max5→2（mean2.44→2.0、cares5.34→5.48）。→care1.0是情境依赖部分尾救：F=.70清hard/g5尾并把g3 max9→5；F=.90 g5+care1.0只改善均值/p90、max8仍在，只有hard care1.0到2；深疲劳g3/g5停在max5、hard→2；无万能旋钮/构造玩具/非真实依恋她证据。测试断言docs=50/tests17/新docs/summary含CARE-RELIABILITY TAIL RESCUE — PARTIAL, 100-SEED CORRECTED/max9->7->7->5/max STAYS8；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（15:24:50）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.14GB、C盘free18.30GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套63/63过（159.16s；S2-246已push`4975854`）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
