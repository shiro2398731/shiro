# 阶段II·第238轮 S2-237：证据台账同步疲劳储备闸有限/负结果——≤.45完全惰性；.55/.65/.75只买微小高F/unmet缓解（≤1.35步/.08）、无harms/nov收益；不推荐/默认0未变；grounded docs43→44、tests14不变、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs43→44（加fatigue_guard_limited.md）；tests不变14；summary追加FATIGUE-RESERVE GUARD—LIMITED/NEGATIVE（S2-236，fatigue_guard_energy默认0不变：若将explore且E≤threshold改rest）：阈值≤.45四情境完全惰性（现有E≤.35 rest已覆盖；explore少在低E）；.55/.65/.75仅换到少量额外rest→F=.70 E=.80 guard.75高F10.10→9.15/unmet.59→.51/harms13.82→13.85/nov同/explores≈；E=.50 guard.65/.75高F8.75→7.80/7.55；E=.15 guard.55/.75高F6.10→5.15/4.75/harms13.93→13.90/nov同；F=.10 guard.65/.75只把高F.15→0/harms/nov/explores不变；来自少数explore→rest（rest fear−.03 vs explore−.01），非伤害控制/非新奇收益；无harms或nov收益；不推荐为新机制、保留limited/negative finding；构造玩具/非真实依恋或她证据。测试断言docs=44/tests14/新doc/summary含FATIGUE-RESERVE GUARD—LIMITED/NEGATIVE与not recommended as a new mechanism；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（14:58:48）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.23GB、C盘free18.32GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套60/60过（136.99s；S2-236已push`aa5ff36`）；grounded测试34组过。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
