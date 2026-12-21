# 阶段II·第240轮 S2-239：证据台账同步时长尾部——k60最坏harms5–7、nov最坏floor升、safe最坏min≈101、cares全run=1；但highF尾不随时长降（hard max1/g3max7固定）；代价尾部极端（rests中位251–264/explores中位13/max18）——最坏run伤害改善但几乎全run极保守、非免费；grounded docs44→45、tests14不变、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs44→45（加harm_guard_duration_tail_risk.md）；tests不变14；summary追加HARM-GUARD DURATION TAIL（S2-238，40seed F=.70/p_harm=.45，k=0/20/30/60）：nocare harms中位14/13/10/6、p9015/14/11/6、max15/15/12/7；hard中位11/10.5/9/6、max12/12/11/6；g3中位11/11/9/6、max12/12/11/6（k30已max11–12、k20尾部改善很小）。k60 novelty最坏min升（nocare15.74→16.51、hard15.69→16.38、g3 15.68→16.38）、safe最坏min≈101–102（原54–60）、cares全run=1（hard/g3，k0中位13/11、max20/19）。但**high-fear尾部不随时长再降**（hard max1/p901与g3 max7/p903.1全程固定；nocare max16→14仅k25后不降）。代价极端：k60 rests中位251.65/263.65/263.43、explores中位13.03/12.65/12.65且max18三模式（k0中位31/24/26、max39/38/36）——几乎每条run都极保守，连最敢探seed也≤18次冒险探索。k30较不极端折中（harms max11–12、g3高F max7、explores中位21–23）；k60适合最怕坏run伤害但几乎放弃冒险探索/照看触发；无免费最优；k40/50尾部及100seed尾部未扫；构造玩具/非真实依恋剂量她证据。测试断言docs=45/tests14/新doc/summary含HARM-GUARD DURATION TAIL与high-fear tail does NOT improve with longer duration；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（15:02:46）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.16GB、C盘free18.31GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套60/60过（141.20s；S2-238已push`78e5d7b`）；grounded测试35组过。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
