# 阶段II·第245轮 S2-244：证据台账同步软增益升级尾救——g5在F=.70闭尾到hard基线max9→2（k30 cares+0.52/rest+2.2；k60近零），但F=.90 g5 max8/g8 max7仍>hard6、深疲劳g5 max8不变/g8 max5=h均值稍高、低恐白付cares+.57~.60/rest+2.5~2.9——部分尾救非普适；grounded docs46→48/tests15→16、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs46→48（加soft_gain_escalation_residual_tail.md、soft_gain_escalation_100seed_validation.md）；tests加入test_severe_soft_gain_escalation_validation.py（15→16）；summary追加SOFT-GAIN ESCALATION—PARTIAL TAIL RESCUE（S2-242 40seed + S2-243 fresh100；postcare30固定，postharm k30/60；hard/g3/g5/g8）：fresh100 F=.70 k30 g3高F均值.94/med0/p903/max9→g5 .29/0/1/2（=hard .29/0/1/2）、unmet.073→.026、harms9.48→9.47、nov16.78同、safe/explores≈；代价cares3.82→4.34(+.52)、rests235.0→237.2(+2.2)。F=.70 k60 g3→g5高F.94/0/3/9→.29/0/1/2，harms5.76/nov16.95/cares1.00/safe114.1/rests263.4→263.6/explores12.61→12.59≈全同（近零可测代价）。**非普适**：F=.90 k30/k60 g5高F均值4.15/med3/p908/max8仍>hard2.94/p904/max6；g8均值2.98≈hard但max7>hard6；深疲劳E=.15 k30 g5均值3.32/p905/max8（max不变）、g8均值2.76>hard2.44/p905/max5；低恐惧F=.10/.50无高F收益却付g5 cares+.57–.60/rests+2.5–2.9（k30；k60近免费）。机制：更高gain在更低excess饱和p_care→减少边际漏求助；g5位于g3低cares与hard硬门槛之间。无普适最佳gain：真有阈上高F时g5值得；低恐g3更省；F=.90/深疲劳残尾仍在需更强/更多照看或另机制；g5全边界/时长网格验证未扫；构造玩具/非真实依恋剂量她证据。测试断言docs=48/tests16/新docs/summary含SOFT-GAIN ESCALATION — PARTIAL TAIL RESCUE/NOT universal/g5 .29/0/1/2 (=hard .29/0/1/2)；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（15:16:42）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.19GB、C盘free18.30GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`5767907`/`20ca994`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
