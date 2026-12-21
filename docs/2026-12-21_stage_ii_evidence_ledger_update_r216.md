# 阶段II·第216轮 S2-214：证据台账同步尾部风险——means隐藏最坏情形取舍：g1砍高F尾部但harms尾部+3；hard高F尾部最优却harms/cares尾部最重；g3中位≈hard但高F尾部不如hard；所有照看降低safe探最坏底；无统治最优/纯玩具；grounded docs29→31/tests8→9、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs29→31（加severe_soft_tail_risk.md、severe_soft_tail_100seed_validation.md）；tests加入test_severe_soft_tail_validation.py（8→9）；summary追加TAIL RISK fresh100 confirmation（F=.70 p_harm=.45，每seed median/p90/max）：nocare harms14/15/16、高F14/16/16、unmet.88/.92/.92、cares0、safe min51/med74/p9085；hard harms17/19/20、高F1/3/6、unmet.10/.21/.34、cares33/38/42、safe31/52/62；g1 harms16/17/19、高F5/9/11、unmet.35/.54/.73、cares17/22/25、safe40/63/72；g3 harms17/18/19、高F1/4/10、unmet.10/.31/.54、cares26/32/35、safe37/56/66。g1砍高F尾部（中位14→5/p9016→9/max16→11）但harms尾部+3（max16→19）；hard高F尾部最优（p903/max6）却harms/cares尾部最重（max20/42）；g3中位高F≈hard但尾部不如hard（p904>3/max10>6）、harms/cares尾部较轻；所有照看降低safe探最坏底（min51→40/37/31）。均值隐藏尾部取舍/无统治性最优/无免费照看/风险口径改变排序；构造100seed玩具/非真实照看依恋剂量她证据。测试断言docs=31/tests9/新docs/summary含TAIL RISK (fresh100 confirmation与No dominating mode, no free care；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（14:05:46）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.14GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套55/55过（94.13s；S2-213已push`1de8266`，积压清零）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
