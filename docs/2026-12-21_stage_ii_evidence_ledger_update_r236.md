# 阶段II·第236轮 S2-235：证据台账同步时长曲线100seed确认——平滑严格递减、无k30阈值；nocare harms13.87/12.98/11.40/9.82/8.81/8.14/5.91、hard+care30 11.06/10.55/10.07/9.48/8.48/7.91/5.76、g3+care30 11.24/10.77/10.21/9.48/8.46/7.92/5.76；rests/explores/safe/avoids严格单调；k60极保守（rests250–264/explores12.6–12.9/cares≈1）非免费；grounded docs42→43/tests13→14、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs42→43（加harm_guard_duration_100seed_validation.md）；tests加入test_severe_harm_guard_duration_validation.py（13→14）；summary在CORRECTED S2-232后追加DURATION FRESH100 CONFIRMATION（S2-234，seeds1000–1099，k=0/20/25/30/35/40/60）：nocare harms13.87/12.98/11.40/9.82/8.81/8.14/5.91、hard+postcare30 11.06/10.55/10.07/9.48/8.48/7.91/5.76、g3+postcare30 11.24/10.77/10.21/9.48/8.46/7.92/5.76；k20→25降幅1.58/.48/.56、k30→35降幅1.01/.97/1.02仍实质→无k30阈值；rests/explores/safe/avoids严格单调、nov总体升（k60 16.93/16.95/16.95）；k60极保守（nocare rests250.02/explores12.90/avoids23.75 vs k0 102.31/30.04/192.99；hard/g3 rests263.6/263.4、explores12.59/12.61、cares1.00/1.00 vs k0 13.78/12.30）；高F额外时长不改（hard.29/g3.94由postcare30给定）；时长是连续交换曲线、无免费最优、k30只是折中点非普适；k>60与时长×边界/尾部交互未扫；构造玩具/非真实依恋剂量她证据。测试断言docs=43/tests14/新doc/summary含DURATION FRESH100 CONFIRMATION与no k30 threshold；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（14:54:41）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.12GB、C盘free18.31GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套60/60过（135.52s；S2-234已push`00c5e3b`）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
