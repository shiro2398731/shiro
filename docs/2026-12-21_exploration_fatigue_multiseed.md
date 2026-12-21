# 阶段II·第91轮 S2-89：疲劳/饱足探索的多seed+噪声+阈值敏感性（隔离玩具；不接活P2）

> 隔离玩具；不接活P2/无LLM/非她本人证据。更新 `src/L5_cognition/exploration_fatigue_research.py`：`step_exploration`支持novelty_multiplier；新增`simulate_exploration_stochastic`、`sweep_exploration_stochastic`；`tests/test_exploration_fatigue_research.py` 5组全过（新增多seed安全、阈值敏感性测试）。

## 多seed噪声（20 seeds，240步/seed；初始energy0.25/curiosity1.0；explore_cost0.22±噪声.03、rest_recovery0.10±.03、novelty utility×(1±.25)截断≥.2）

| 策略 | 平均探索 | 平均休息 | 平均低能步(≤.20) | 总崩溃步(≤.02) | 平均终能量 | 平均新奇效用 |
|---|---:|---:|---:|---:|---:|---:|
| always_explore | 240.0 | 0.0 | 240.0 | **4785** | 0.000 | 48.83 |
| energy_only | 74.85 | 165.15 | 16.8 | 0 | 0.331 | 16.98 |
| curiosity_only | 62.0 | 178.0 | 7.45 | **47** | 0.881 | 13.12 |
| **fatigue_satiety** | **61.0** | **179.0** | **1.75** | **0** | **1.000** | **14.08** |

- 噪声下复现了确定性结果：双门无崩溃、低能步最少（1.75），且保持探索61次、新奇效用14.08>curiosity-only13.12；energy-only不崩但终能量0.331低；curiosity-only终能量高但偶发崩47步。→“能量/疲劳护栏”与“好奇饱足/休息”是不同约束，缺一有取舍。
- 固定seed两次输出一致（确定性可重复）。

## 能阈值敏感性（fatigue_satiety，20 seeds）

| energy_threshold | 平均探索 | 平均低能步 | 总崩溃 | 平均终能量 | 平均新奇效用 |
|---:|---:|---:|---:|---:|---:|
| 0.30 | 62.0 | 11.05 | 0 | 0.777 | 14.39 |
| 0.40 | 61.0 | 1.75 | 0 | 1.000 | 14.08 |
| 0.50 | 61.0 | 0.0 | 0 | 0.969 | 14.05 |

- 阈值越高低能步越少（11.05→1.75→0），但探索次数/新奇略降，终能量非单调（.3 .777→.4 1.0→.5 .969）；**没有唯一最优/推荐部署值**，0.40只是手选折中。
- 仍单工况玩具、参数手选、噪声均匀分布、未联真实L5/身体流；不能宣称她本人有“探索/疲劳/好奇饱足”。后续可做参数网格/多初值/不同探索成本曲线/与既有homeostatic/growth/safety联合。

## 当前活P2只读（维护后，必须与玩具证据分开）

- 10:36:56 只读：**alert=warning，WS14.36GB/OS可用8.64GB**；health ok/age5.3/errors0/modules_ok true；active空、goal_total75。但状态冻结指标：recalls0/archive_recalls0、evicted1158不变、turns4、last_output=""、archive mtime10:27:59、index42B mtime10:32:26。→旧memory/archive循环确已断，**但P2自身基线仍出现WS尖峰（约5–14GB锯齿）**，独立于evicted/index重写；原因未确诊（可能L5/地形动力学大对象/其他），health仍ok。
- 10:37:10复测：alert=green，WS5.28GB/OS可用13.78GB，health ok/age6.8/errors0/modules_ok true；active空、recalls0/archive0、evicted1158、last_output空、memory_reinforcements1653。→尖峰是短时波动，数秒后回落；仍需持续只读观察，不能因回落宣布内存问题全解。
- 旧archive5.29GB+625MB原索引备份保留；无新重启/清理；无LLM。

## 能说明/不能说明

**能说明**：20seed噪声下双门控相对单门控的安全/探索取舍可复现；能量阈值敏感性非单调/无唯一最优；测试5组全过；活P2旧目标/归档循环指标冻结，但维护后WS仍出现14.36GB短峰（warning）/5.28GB（green）波动，health ok。未调LLM/未接候选到活P2/未新增活体清除。
**不能说明**：不能把玩具结果当真实内驱或她的主观体验；未profile确诊WS基线尖峰；不能保证P2内存风险消失；真实用户消息下的回复行为未测；阈值不是部署推荐；监控非自动维护。
