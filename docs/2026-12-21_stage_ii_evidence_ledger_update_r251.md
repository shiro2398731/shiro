# 阶段II·第251轮 S2-250：证据台账同步高gain×可靠性尾救——100seed确认F=.90 g8+care1.0=hard care1.0清尾（mean2/med2/p902/max2）省cares.55/rests3.2；E=.15 g12+care1.0清尾省cares.33/rests2.2；F=.70 g5+care1.0最省0尾比hard care1.0省.91/4.6；额外gain白付cares/rests；只尾救/照看效率、不改harms≈9.5/nov≈16.75；含40seed对比；grounded docs50→52/tests17→18、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs50→52（加high_gain_reliability_tail.md、high_gain_reliability_100seed_validation.md）；tests加入test_severe_high_gain_reliability_validation.py（17→18）；summary追加HIGH-GAIN x RELIABILITY TAIL COMBO（S2-248 40seed + S2-249 fresh100；postcare30+harm30；soft gain5/8/12/20 × care .8/.9/1.0 vs hard）：清极端残尾需两旋钮匹配情境、100seed方向复现但节省幅度收窄。F=.90 g8+care1.0高F mean2.00/med2/p902/max2=hard care1.0，cares6.89<7.44（−.55，40seed−.70）、rests238.6<241.8（−3.2，40seed−4.5），harms9.51/unmet.24/nov16.74/explores20.59≈同；g8 care.8/.9仍max7/6；g5+care1.0仍max8（mean2.67/p904）；g12/g20 care1.0同清尾但cares7.06/7.21更多（g8最省）。E=.15 F=.70：g8+care1.0仍mean2.44/p903.2/max5；g12+care1.0 mean2.00/med2/p902/max2=hard care1.0，cares5.15<5.48（−.33，40seed−.47）、rests243.2<245.4（−2.2，40seed−3.5），harms9.52≈9.50、unmet.11/nov16.75同；g20 care1.0同尾cares5.28更多。F=.70 g5+care1.0最省0尾（高F0/max0/unmet0、cares4.57、rests237.8、harms9.49、nov16.76），比hard care1.0省cares.91/rests4.6；更高gain g8/g12/g20 care1.0无进一步高F收益只多+.39~.71 cares/+1.3~3.2 rests；g5 care.8有高F.29/max2（100seed非max1）、cares4.34。情境分档（玩具）：F=.70 g5+care1.0；极端F=.90 g8+care1.0；深疲劳E=.15 g12+care1.0；收益仅更少照看/休息（尾同hard care1.0），非harms/nov收益；无一档通吃；构造玩具/非真实依恋她证据。测试断言docs=52/tests18/新docs/summary含HIGH-GAIN x RELIABILITY TAIL COMBO、direction replicates at100 with narrower savings、g8+care1.0 high-fear mean2.00/median2/p902/max2 equals hard care1.0；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（15:34:16）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.19GB、C盘free18.30GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`f965fe2`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
