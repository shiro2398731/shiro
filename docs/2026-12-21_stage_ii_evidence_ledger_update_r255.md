# 阶段II·第255轮 S2-254：证据台账同步漏求助紧迫升级——正面动态候选（F=.70 g3 care.8 esc.5高F mean.94→.55/max9→2/cares+.17/rests+1.0；深疲劳g3 care1.0 esc2.0=hard care1.0清尾且cares4.43<5.48/rests241.3<245.4、优于g12 c1.0；g5 care.8在F=.70无尾益只多cares；F=.90仅部分max→3–4；低/中恐小保费；100seed确认40seed方向、F=.70幅度略小）；grounded docs52→54/tests18→19、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs52→54（加urgency_escalation_missed_care.md、urgency_escalation_100seed_validation.md）；tests加入test_severe_urgency_escalation_validation.py（18→19）；summary追加MISSED-CARE URGENCY ESCALATION—POSITIVE DYNAMIC CANDIDATE（S2-252 40seed + S2-253 fresh100；severe_soft_escalation默认0；effective_gain×(1+escalation·min(missed_care_streak,8))；streak在care>0且excess>0却未获seek_care的步骤+1，成功seek_care后重置）：首个有效的状态自适应机制“没被接住越久越急、被接住就恢复省”。F=.70 g3 care.8 fresh100 esc0/.25/.5/1/2：高F.94/.68/.55/.55/.55、p903/2/2/2/2、max9/5/2/2/2、unmet.073→.048、harms9.48→9.44、cares3.82/3.98/3.99/4.15/4.24、rests235.0/235.6/236.0/236.8/237.2——esc.5以cares+.17/rests+1.0把max9→2、mean.94→.55（40seed曾max1/.28、+.15，方向复现、100seed幅度略小）；esc>.5饱和只多cares。g3 care1.0 esc.5 mean.30/max1、cares4.24（比g5 care.8 cares4.34省且尾更好，但仍不如g5 care1.0 zero-tail cares4.57）；g5 care.8在F=.70高F.29/max2全程不变，cares4.34→4.50/rests237.2→238.8——升级对g5残尾无益只多保费，不替代care1.0/g5。深疲劳E=.15 fresh100 g3 care1.0 esc0/.25/.5/1/2：高F3.53/3.19/2.84/2.21/2.00、p905/5/5/3/2、max5/5/5/5/2、cares4.42/4.39/4.35/4.35/4.43、rests233.8/235.4/237.2/240.1/241.3、harms9.83/9.75/9.64/9.48/9.45、unmet.186→.110、nov16.77；esc2.0=hard care1.0清尾（mean2/med2/p902/max2）且cares4.43<5.48（−1.05）、rests241.3<245.4（−4.1）、harms9.45<9.50，也优于静态g12 care1.0（5.15/243.2）；g3 care.8 esc2.0=静态g8 care1.0尾（2.44/p903.2/max5）但cares4.33<5.04、rests238.8<240.9、harms9.51<9.59（仍max5非hard2）；g5 care1.0 esc.5同样mean2/max2、cares4.64。F=.90仅部分：g3 care1.0 esc0/.25/.5/1/2 mean3.95/3.50/3.11/2.82/2.65、p908/6.1/4.1/4/3、max8/8/8/5/3、cares5.83→6.27；g5 care1.0 esc0/.25/.5/1/2 mean2.67/2.47/2.36/2.34/2.34、max8/6/4/3/3、cares6.46→6.69；均不到hard/g8 care1.0的mean2/max2（虽比g8 cares6.89/hard7.44省cares）；g3 care.8 esc2仍mean3.48/max7。低/中恐F=.10/.50高F不变（0；.61/max2），esc.25只小保费cares+.07~.18/rests+.7~.9。→结构化动态尾救：F=.70 g3与深疲劳大省且有效、F=.90部分、g5残尾无益；100seed草稿纯玩具/非真实依恋她证据/未接活。测试断言docs=54/tests19/新docs/summary含MISSED-CARE URGENCY ESCALATION — POSITIVE DYNAMIC CANDIDATE、esc.5 cuts max9->2 and mean.94->.55 at cares+.17/rests+1.0、cares4.43<5.48 (-1.05), rests241.3<245.4 (-4.1)；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（15:51:33）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.24GB、C盘free18.30GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套65/65过（231.77s；S2-253已push`7ebf6c6`）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
