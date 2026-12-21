# 阶段II·第227轮 S2-226：证据台账同步伤害后保护窗——nocare无照看也降harms13.87→9.82/nov16.62→16.77/safe74→94但高F11.05→10.57≈不降、rests102→204/explores30→21；hard/g3 postharm30 harms9.97/9.96；postcare30补高F.29/.94；both30 harms9.48/9.48、nov16.76/16.78、cares5.19/3.82但rests242/235、explores20.56/20.58；F=.10照看后窗几乎无额外收益（both≈postharm）/伤后刹车仍有效；伤控与恐惧缓解是不同工具；grounded docs36→38/tests11→12、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs36→38（加post_harm_protection_window.md、post_harm_guard_100seed_validation.md）；tests加入test_severe_harm_guard_validation.py（11→12）；summary追加POST-HARM PROTECTION WINDOW（40seed+100seed）：伤后保护窗k30（每次伤害后30步内想explore改safe_probe；独立于照看与照看后窗；默认0）：F=.70 nocare none→postharm30 harms13.87→9.82、nov16.62→16.77、safe74→94、avoids193→81、高F11.05→10.57≈不降，rests102→204/explores30→21；hard none/postharm30/postcare30/both30 harms17.50/9.97/11.06/9.48、高F1.28/.92/.29/.29、nov16.19/16.72/16.57/16.76、rests146.6/235.9/222.1/242.0、cares32.49/6.77/13.78/5.19、explores38.94/21.65/23.78/20.56、safe50.55/92.78/87.19/95.53；g3 none/postharm30/postcare30/both30 harms16.73/9.96/11.24/9.48、高F1.86/1.58/.94/.94、nov16.30/16.73/16.57/16.78、rests137.2/228.0/203.0/235.0、cares26.11/5.25/12.30/3.82、explores37.16/21.64/24.30/20.58、safe55.36/92.89/85.98/95.59。F=.10 nocare none→postharm30 harms14.76→10.44/高F.24→0/nov16.63→16.75/rests105→218/explores32→23；hard/g3 both30≈postharm30单独（10.36/10.39 vs10.42/10.42），postcare30单独仍留高F.24且多cares；无恐惧可缓时照看后窗几乎无额外收益、伤后刹车仍有效。→post-harm=伤控（独立于照看/不降fear）；post-care=照看后的节奏+恐惧缓解；both最低harms/最佳新奇/高F平衡但rests最多/explores最少/照看次数少（伤少触发）；无免费最优；构造玩具/非真实依恋剂量她证据。测试断言docs=38/tests12/新docs/summary含POST-HARM PROTECTION WINDOW与acts as an injury brake even with no care；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（14:33:30）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.09GB、C盘free18.32GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套58/58过（115.16s；S2-225已push`ca226f0`，积压清零）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
