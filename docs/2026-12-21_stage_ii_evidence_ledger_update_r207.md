# 阶段II·第207轮 S2-205：证据台账同步张力门槛100seed正式验证——纯高张力gate≈fear-only不劫持soothe；F=.40 gate改善缓解成本近同；F=.70 hard gate=fear-only、soft gate仍改善；非免费/纯玩具；grounded docs25→26/tests7→8、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs25→26（加severe_tension_gate_100seed_validation.md）；tests加入test_severe_tension_gate_validation.py（7→8）；summary追加TENSION-GATE FRESH100 CONFIRMATION：纯高张力F=.10 gate vs fear-only近似等效且不劫持soothe（hard高F.18 vs0、cares32.30 vs31.29、harms18.16 vs18.11、finalT.009 vs.012；soft g3 .18 vs0、cares26.19 vs25.35、harms17.46 vs17.35、finalT.011 vs.009；nocare finalT.348；care模式finalT<.023）。F=.40中等恐惧+高张力：gate改善缓解成本近同（hard高F.54 vs1.30/unmet.020 vs.083/cares32.63≈32.39/harms17.94≈17.92；soft .56 vs1.32、.020 vs.084）。F=.70高恐惧：hard gate==fear-only逐项相同（.98/.095/17.47/32.24）；soft gate仍把高F1.62→.99/unmet.143→.096成本近同。张力门槛玩具中合理组合信号，纯高张力仍付照看成本/非免费最优；构造玩具/非真实照看依恋剂量她证据。测试断言docs=26/tests8/新doc/summary含TENSION-GATE FRESH100 CONFIRMATION与near-equivalent；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:43:32）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.62GB、C盘free18.57GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套54/54过（86.28s；S2-204已push`b9b12fd`）；套后temp `big.jsonl=0`、`dsh_p2_guard_*`=0，测试泄漏修复持续生效。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
