# 阶段II·第146轮 S2-143：价值感知混合safe回退的100新seed复核——温和小增新奇(~4%)、无unmet爆炸、保护略付代价；.12/.30与recover一致（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感证据。新增`tools/stage_ii_mix_validation.py`（输出`data/experiments/stage_ii_mix_validation.json`）与`tests/test_mix_validation.py`（2组全过）。100个新seed（1000–1099）×400步，p_harm=.45；safe_novelty=.02/.12/.30；全部策略/值total_crashes=0。

## 结果（100seeds均值；safe_novelty=.02低值档）

| 策略 | 新奇总量 | 高恐惧步 | 平均伤害 | 未满足 | 低能步 | 冒险/安全探索 | 最终谨慎 |
|---|---:|---:|---:|---:|---:|---|---:|
| integrated | 12.841 | 45.08 | 21.39 | 10.299 | .71 | 46.82 / 36.59 | 0 |
| adaptive_recover .003 | 10.683 | .45 | 16.35 | .193 | .67 | 36.41 / 60.47 | .433 |
| adaptive_value_aware(全休息) | 12.944 | .64 | 22.70 | **25.796** | .52 | 49.67 / 5.00 | .456 |
| **adaptive_value_mix** | **11.131** | **.53** | **16.95** | **.223** | **.54** | 38.29 / 55.97 | .428 |

（safe_novelty=.12/.30时 adaptive_value_aware、adaptive_value_mix与adaptive_recover逐项完全相同：.12新奇16.730、.30新奇27.615，高F.45/伤害16.35/unmet.193/低能.67/冒险36.41/安全60.47/谨慎.433。）

## 解读（仅玩具；修正40seed幅度）

- **低值safe=.02：复现但幅度变小**。mix新奇11.131 vs recover10.683（**+.448，约+4.2%**；40seed为+.646≈+6%），仍<全休息value_aware12.944<fixed12.841——温和小增，不是大突破。
- **没有好奇unmet爆炸**：mix unmet.223≈recover.193（+0.03），远好于全休息25.796；每3步/高好奇时的safe探索足够维持好奇不被长期积压。
- **保护略付代价**：mix harms16.95>recover16.35（+.60）但≪fixed21.39；高F.53>recover.45但<1、≪fixed45.08；低能.54<recover.67<fixed.71（休息减少低能）；冒险38.29>rec36.41<fixed46.82；安全55.97<rec60.47>fixed36.59；谨慎.428<rec.433。保护略让位但远未退回fixed冒险率/伤害。
- **.12/.30与recover完全相同**：EMA初始.12不跌破阈值.06，mix不启用；改进只发生在低价值safe区。
- 结论：定期/高好奇仍走safe的混合回退，在100新seed上**确有但温和**的新奇收益（4%），同时避免全休息的unmet爆炸，保护只小损；不能吹成“解决低价值safe问题”，也没恢复fixed新奇。是否值得.60伤害代价/能否用更平滑限频或学习safe成本仍是开放问题。测试2组（低值小增/无unmet爆炸/保护小损、.12/.30与recover一致、全崩0/复现）全过。
- 局限：手选EMAα=.2/阈值.06/每3步/高好奇.85、0–1状态/独立伯努利风险/构造玩具/无真实延迟多威胁；100新seed只验证此模型；非她本人内驱/主观体验/行为证据；未接活P2/无LLM/不可部署或诊断。

## P2审计

- 本轮`stage_ii_postrepair_audit`继续`ok=true`、critical/warnings=[]（见工具输出；上轮11:50:58 WS0.17GB/OSfree20.89/disk20.02）；维护后基线稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_mix_validation.py
.\.venv\Scripts\python.exe tests\test_mix_validation.py   # 2组全过
```
