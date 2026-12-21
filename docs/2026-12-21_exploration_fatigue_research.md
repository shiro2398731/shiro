# 阶段II·第90轮 S2-88：隔离候选——疲劳+好奇饱足双门控探索（toy；不接活P2）

> 隔离玩具仿真；**不接活P2、未调LLM、不是她本人行为/情感/本能证据**。新模块 `src/L5_cognition/exploration_fatigue_research.py`；测试 `tests/test_exploration_fatigue_research.py` 3组全过。参数手选、单一工况，只说明候选机制内部行为，不可外推为部署值。

## 候选机制

`ExplorationState{energy,curiosity,tension,explores,rests,low_energy_steps,crashes,novelty_total}`，决策只看数值（不读词）：
- always_explore：总探索；
- energy_only：`energy>0.40`才探索（只有疲劳护栏）；
- curiosity_only：`curiosity>0.35`才探索（只有饱足护栏）；
- **fatigue_satiety**：`energy>0.40 且 curiosity>0.35`才探索（双门）。
步进（默认）：探索 energy−0.22、curiosity−0.30（下限0）、tension+0.10；休息 energy+0.10、curiosity+0.10（上限1）、tension−0.06；energy压到[0,1]；探索的新奇效用`max(0.2, 探索后curiosity)`累计。低能线0.20、崩溃线0.02。
初始：energy=0.25、curiosity=1.0、240步。

## 结果（实际运行输出）

| 策略 | 探索次数 | 休息次数 | 低能步(≤.20) | 崩溃步(≤.02) | 终能量 | 新奇效用累计 | 终tension |
|---|---:|---:|---:|---:|---:|---:|---:|
| always_explore | 240 | 0 | 240 | 239 | 0.00 | 48.7 | 24.00 |
| energy_only | 75 | 165 | 15 | 0 | 0.25 | 16.8 | 0.10 |
| curiosity_only | 62 | 178 | 8 | 2 | 0.88 | 13.1 | 0.04 |
| **fatigue_satiety** | **61** | **179** | **2** | **0** | **1.00** | **14.0** | **0.00** |

- 只无限探索→很快耗尽/崩；只守能量→不崩但长期低能量、结束时只有0.25；只守好奇饱足→最终能量高但早期低能/偶发崩；双门→安全余量最好(崩0、低能仅2)、保持探索61次且新奇效用14.0>curiosity_only13.1。
- 测试：test always_explore过度耗尽；单护栏不足、双门更安全；新奇效用取舍与纯数值决策（不含opaque词/LLM）。3组全过。
- 意义（仅玩具层面）：疲劳/能量护栏与好奇饱足/休息倾向是两个不同约束；前者防硬耗竭，后者防“不累也机械继续探索/低回报重复”；双门可产生“安全时探索、饱足/疲劳时休息”的自发节律。若要将来做真实影子评估，需多seed/多工况/能耗曲线/恢复曲线和消融；当前不能当活P2证据。

## 当前活P2只读状态（维护后，10:35:33；非本候选接入证据）

- 授权维护后P2 child PID13976、health ok/age8.8s/errors0/modules_ok true；active空、gate no_recent、blocked=memory_goal_fallback_disabled；goal_total75。
- recalls0/archive_recalls0、evicted1158不变、memory_reinforcements1653不变；turns4全为启动seed heard、goal_history0、last_output=""、last_recall=""；archive mtime10:27:59、index42B mtime10:32:26均不再写。
- WS8.84GB、OS可用17.01GB、C盘21.04GB、alert green；日志仍只显示“你感”被自主输出质量闸拦下，无framework expression。前几轮趋势维护后WS6–9GB，仍需继续只读观察（早先重启瞬时曾12.96GB warning）。
- 说明：以上是维护/资源观察，不是新内驱候选证据；活P2碎片是旧记忆语言回声，已阻断；本候选仍玩具隔离。

## 边界/未做

- 未接活P2/未改P2为本候选/未调LLM；未用真实用户消息测试回复闸；未删archive/索引备份；未做多seed统计/参数敏感性（手选值仅探索性）。
- 后续可做：多seed+参数敏感性（探索成本/恢复率/阈值），或与instinct_research既有homeostatic/growth/safety联系起来；当前先记录。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_exploration_fatigue_research.py
```
