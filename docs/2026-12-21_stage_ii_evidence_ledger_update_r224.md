# 阶段II·第224轮 S2-223：证据台账同步保护窗尾部风险——k30最坏harms≤13<无照看16、hard高F max2、g3/g1残尾9/10；safe最坏min66/62/62>51；cares尾降；novelty近等非严格不降（hard中位/p90低~.1、min更高）；代价多休息少探索；grounded docs34→36/tests10→11、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs34→36（加protection_window_tail_risk.md、protection_window_tail_100seed_validation.md）；tests加入test_severe_protection_tail_validation.py（10→11）；summary追加PROTECTION-WINDOW TAIL RISK（40seed+100seed）：fresh100 nocare harms14/15/16、高F14/16/16、unmet.88/.92/.92、safe min51/med74/p9085、cares0；hard k0 harms17/19/20、高F1/3/6、cares33/38/42、safe31/52/62；hard k30 harms11/12/12、高F0/1/2、unmet0/.09/.17、cares14/18.1/21、safe66/89/101.1；g3 k0 harms17/18/19、高F1/4/10、cares26/32/35；g3 k30 harms11/12/12、高F0/3/9、cares12/16/17、safe62/87.5/100；g1 k30 harms11.5/12/13、高F3/9/10、cares9/12/15、safe62/85.5/99.1。→k30最坏harms≤13<无照看16；hard k30高F max2；g3 k30 p904→3但max9残尾仍在（k0 max10）；g1 max10；safe最坏min66/62/62>51（k0仅31/37）；cares尾max21/17/15<42/35；novelty近等非严格不降：fresh100 hard k30中位/p9016.53/17.10比nocare16.64/17.20低~.1（40seed曾略高未复现），但min15.78>15.63；g3/g1中位/p90≈nocare且min更高。→k30尾部好处100seed复现；g3/g1高F残尾不可忽略，均值≈不能当尾部≈；成本仍多休息/少冒险探索（S2-216/219）；构造玩具/非真实依恋剂量她证据。测试断言docs=36/tests11/新docs/summary含PROTECTION-WINDOW TAIL RISK及g3 k30 high-fear p90 down4->3 but max9 residual tail remains；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（14:25:08）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.05GB、C盘free18.54GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套57/57过（110.75s；S2-222已push`f9979b1`）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
