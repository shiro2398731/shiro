# 阶段II·第145轮 S2-142：价值感知的混合safe回退——低价值safe时每3步/好奇高仍探索，保住unmet、小增新奇，但保护略付代价（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感证据。`integrated_safety_exploration_research.py`新增`adaptive_gate_value_aware_mix`与helper中的`adaptive_value_mix`；`tests/test_integrated_safety_exploration.py` 11组全过（新增混合回退测试）。40 seeds×400步，p_harm=.45；safe_novelty=.02/.06/.12/.30。

## 机制

- 与value_aware同样维护safe价值EMA（初始.12；每次safe探索后EMA=.8*EMA+.2*safe_novelty）、caution按recover(.003)在safe/rest衰减、冒险伤害+.15/无伤冒险−.02。
- 当谨慎拦下冒险且可探索（E>.22,C>.35）：
  - 若safe价值EMA≥阈值.06 → safe（与recover一致）；
  - 若低价值EMA<.06：不再全部休息，而是**step%3==0 或 curiosity>0.85 时仍做safe探索，其余rest**（定期/高好奇时维持探索，避免上轮全休息导致好奇积压）。
- 低价值safe本应不“值钱”；但仍定期走一走来维持好奇/安全之间的折中。

## 结果（40seeds均值；全部策略/值total_crashes=0）

| safe_novelty | 策略 | 新奇总量 | 高恐惧步 | 平均伤害 | 未满足 | 低能步 | 冒险/安全探索 | 最终谨慎 |
|---:|---|---:|---:|---:|---:|---:|---|---:|
| .02 | integrated | 13.489 | 36.98 | 21.12 | 8.722 | .78 | 48.8 / 32.1 | 0 |
| .02 | recover .003 | 10.698 | .72 | 16.32 | .26 | .75 | 36.5 / 60.3 | .435 |
| .02 | value_aware(全休息) | 13.455 | .93 | 21.95 | **23.155** | .55 | 50.7 / 5.0 | .45 |
| .02 | **value_aware_mix** | **11.344** | **.65** | **16.88** | **.263** | **.70** | 38.9 / **54.8** | .441 |
| .12/.30 | recover & value_aware & mix | 相同：.12=16.728；.30=27.583 | .72 | 16.32 | .26 | .75 | 36.5/60.3 | .435 |

## 解读（仅玩具）

- **低safe值.02：温和的新奇改善**：mix新奇11.344>recover10.698（+.646，约+6%），仍低于fixed13.489；比全休息value_aware的13.455低（没有把safe全停掉，知道回报低也维持适度探索）。
- **没有好奇unmet爆炸**：mix unmet.263≈recover.26，远低于全休息23.155（约1/88）——每3步/高好奇时的safe探索足以防止好奇长期积压。
- **基本保住保护，但有一点点代价**：mix harms16.88略高于recover16.32（+0.56），远低于fixed21.12；高F.65<recover.72≪fixed36.98；低能.70<rec.75<fixed.78；冒险38.9>rec36.5但<fixed48.8；safe54.8<rec60.3但>fixed32.1；caution.441≈rec.435。保护略让位给更多冒险/探索，但不退回fixed的伤害/冒险率。
- **.12/.30时mix与recover完全相同**：初始EMA=.12不跌破阈值，策略不改变；改进只发生在低价值safe区。
- 结论：定期/高好奇强制safe探索的折中，能在低价值safe场景拿回一部分新奇（约6%）而几乎不增加unmet、保护只小损；不是大突破，也没有恢复fixed的新奇；是比“全休息”温和得多的负→微正折中。仍需看是否值得这点伤害代价/其他替代方案。
- 测试11组：低值新奇/unmet/保护取舍、阈值以上与recover一致、全崩0/复现；全过。
- 局限：手选EMAα=.2/阈值.06/每3步周期/高好奇阈值.85、40seeds（未100seed留出）；仅safe回报值、无多替代/真实成本；0–1状态/独立伯努利风险/无真实延迟；仅玩具，不是她本人内驱/主观体验/行为证据，未接活P2/无LLM/不可部署或诊断。

## P2审计（11:50:58）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.89GB、C盘free20.02GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_integrated_safety_exploration.py   # 11组全过
```
