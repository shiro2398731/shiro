# 阶段II·第209轮 S2-207：证据台账同步能量调制soft gain负/限制结果——深疲劳高gain边际不划算；即时能量缩放≈g3且在E=.15/.50被静态g1支配；不推荐/默认未改；grounded docs26→27、tests8不变、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs26→27（加severe_soft_energy_scaling_negative.md）；tests不变8；summary追加NEGATIVE/LIMITED ENERGY-SCALED SOFT GAIN（40seed）：E=.15 gain1→3→4高F4.00→3.70→3.60几乎不增缓解，却harms15.85→16.88→17.18/cares16.02→25.60→28.32/safe62.52→56.00→54.12；E=.80 gain1→3→4高F4.12→1.62→.97/harms15.78→16.93→17.05（精神好时高gain仍值得）。新`severe_graded_soft_energy`（gain按min(1,max(.35,(E−.35)/.45))缩放）**未达低gain疲劳模式**：能量恢复快→scale≈1≈g3；E=.15 adaptive高F4.03≈gain1 4.00但harms16.77>15.85/cares25.10>16.02/safe56.62<62.52（被g1支配）；E=.50 adaptive高F4.38=gain1 4.38但harms16.80>15.82/cares25.38>16.48（被g1支配）；E=.65/.80≈g3但highF3.02/1.80>1.62/1.62。Not recommended/default unchanged/负结果；构造玩具/非真实照看依恋剂量她证据。测试断言docs=27/tests8/新doc/summary含NEGATIVE/LIMITED ENERGY-SCALED SOFT GAIN与Not recommended, default behavior unchanged；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:48:00）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.31GB、C盘free18.56GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 备份审计：`ok=true`、critical/warnings=[]；5快照齐全、manifest全在、总648.99MiB；archive未变、磁盘安全。
- push仍失败；待推`460aab4`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
