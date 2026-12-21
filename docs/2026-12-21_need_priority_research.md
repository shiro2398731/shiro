# 阶段II·第95轮 S2-92：三需求紧迫度加权仲裁 vs 固定阈值优先级（隔离玩具；不接活P2）

> 隔离玩具仿真；无LLM/不接活P2/非她本人内驱或主观体验证据。新模块 `src/L5_cognition/need_priority_research.py`；测试 `tests/test_need_priority_research.py` 3组全过。动作由纯数值状态决定，无词输入；参数手选、单一“资源充足”工况。

## 机制

- 状态：energy、tension、curiosity（随机初值：E∈[.35,.95],T∈[0,.9],C∈[.1,.95]；每步漂移E↓.02±.01、T↑.02±.01、C↑.015±.01，rng seeded）。
- 动作：
  - rest：E+.18、T−.02、C+.03；
  - soothe：T−.25、E−.05、C+.02；
  - explore：C−.28、E−.12、T+.08。
- 策略：
  - `fixed`：E<.35→rest；否则T>.65→soothe；否则C>.45→explore；否则rest。
  - `urgency`：E<.18安全override→rest；否则比较标准化紧迫度 `rest=(.45-E)/.45`, `soothe=(T-.30)/.70`, `explore=(C-.25)/.75`；最大者若≥.08执行，否则rest。
- 20 seeds×300步。

## 结果（20 seeds均值）

| 指标 | fixed固定阈值 | urgency紧迫度加权 |
|---|---:|---:|
| 终能量均值 | 0.934 | **0.991** |
| 终张力均值 | 0.575 | **0.242** |
| 高张力步均值(T≥.80) | **0.00** | 0.10 |
| 低能步均值(E≤.20) | **0.00** | 0.05 |
| 总崩溃步(E≤.02) | 0 | 0 |
| 未满足需求积分均值 | 0.218 | **0.028** |
| 平均休息动作 | 237.6 | 235.65 |
| 平均安抚动作 | 18.75 | 20.35 |
| 平均探索动作 | 43.65 | 44.0 |

- 配对检验：同seed下urgency终张力**20/20更低**、未满足积分**20/20不更高**、终能量**18/20更高**；同seed可复现。
- 测试3组：纯数值动作选择（低能量安全override/高张力安抚/高好奇探索）；配对稳健性；限制——urgency高张力步均值0.10略高于fixed0、低能步0.05略高于0，不能说全指标碾压；本工况双方都0崩溃（资源充足/休息有效），未证明安全性优于fixed。

## 意义/边界

- 玩具层面：固定硬阈值在“多需求同时高”时可能按固定顺序长期偏向一个需求（这里fixed平均张力.575、未满足.218更高）；紧迫度加权能在几乎不牺牲探索/安全的情况下把张力与未满足需求压低。
- **局限**：只测一个资源充足、可随时休息的温和工况；参数手选；未测资源稀缺/高风险/慢性压力；urgency在低能量步/高张力步上有轻微代价；“紧迫度加权”并不是新玄学或已证实的本能，只是可检验的候选仲裁规则；不能作活体证据/部署推荐。

## P2只读状态（10:50:13，第五轮修复后持续稳定）

- child PID31720 WS0.16GB、OS可用20.58GB、alert green；health ok/age0.8s/errors0/modules_ok true、active空、goal_total75。
- turns4仅seed heard、evicted1158不变、memory_reinforcements1653不变、recalls0/archive0、last_output空/last_recall空；archive mtime10:27:59、index42B mtime10:46:11；不再写。
- 未改活P2/未调LLM/未删archive或备份；真实用户输入回复窗口仍未实测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_need_priority_research.py
```
