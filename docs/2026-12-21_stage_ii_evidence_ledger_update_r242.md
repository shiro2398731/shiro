# 阶段II·第242轮 S2-241：证据台账同步时长尾部100seed确认——k60最坏harms5–7、nov最坏min升、safe最坏min92；但highF残尾更重且不降（hard max2/g3 max9）、explores中位12–13/max22、rests中位248–263；g3 k60 cares范围0–2（修正全run=1）；grounded docs45→46/tests14→15、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs45→46（加harm_guard_duration_tail_100seed_validation.md）；tests加入test_severe_harm_guard_duration_tail_validation.py（14→15）；summary追加DURATION TAIL FRESH100 CONFIRMATION（S2-240，seeds1000–1099，k=0/20/30/60）：nocare harms中位14/13/10/6、max16/15/11/7；hard中位11/11/10/6、max12/12/11/6；g3中位11/11/10/6、max12/12/11/6→k60最坏5–7复现。nov最坏min k60 nocare15.63→16.40、hard15.78→16.48、g3 15.68→16.48；safe探min51–66→92、中位115、p90122。**高F残尾100seed更重且不随时长降**：hard max2/p901、g3 max9/p903全k固定（40seed为1/7）；nocare max16→14后固定。**修正S2-238**：hard k60 cares严格全run=1，但g3 k60均值/中位1、范围0–2（并非每run=1；40seed碰巧全1）。全run极保守确认：k60 explores中位12–13/max22/min7–8（k0 max33–40）、rests中位248–263/max273–277；k30较不极端折中（harms max11/explores中位21–23/g3高F max9仍残）。k60压最坏伤害尾/升新奇与safe底但不降fear、需另加恐惧缓解；k40/50及其100seed尾部仍未扫；构造玩具/非真实依恋剂量她证据。测试断言docs=46/tests15/新doc/summary含DURATION TAIL FRESH100 CONFIRMATION与g3 k60 cares range0-2；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（15:06:22）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.21GB、C盘free18.31GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套61/61过（143.76s；S2-240已push`965da59`）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
