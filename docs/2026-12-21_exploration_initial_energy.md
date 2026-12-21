# 阶段II·第94轮 S2-91：疲劳/饱足探索的多初能量工况稳健性（隔离玩具；不接活P2）

> 隔离玩具仿真；不接活P2/无LLM/非她本人证据。`exploration_fatigue_research.py`新增`sweep_initial_energies`；`tests/test_exploration_fatigue_research.py` 6组全过（新增初能量稳健性/边界）。每工况20 seeds×240步、噪声同S2-89（cost/rest±.03、novelty±.25、explore_cost.22/rest_recovery.10、阈值.40/.35）；初curiosity1.0。

## 结果（20 seeds平均；F=fatigue_satiety双门）

| 初能量 | 策略 | 平均探索 | 低能步 | 总崩溃步 | 终能量 | 新奇效用 |
|---:|---|---:|---:|---:|---:|---:|
| .15 | always_explore | 240.0 | 240.0 | 4800 | 0.00 | 48.8 |
| .15 | energy_only | 74.5 | 15.6 | 0 | 0.34 | 16.7 |
| .15 | curiosity_only | 62.0 | 7.5 | **62** | 0.88 | 13.1 |
| .15 | **fatigue_satiety** | **61.0** | **1.2** | **0** | **0.97** | **14.0** |
| .25 | always_explore | 240.0 | 240.0 | 4785 | 0.00 | 48.8 |
| .25 | energy_only | 74.8 | 16.8 | 0 | 0.33 | 17.0 |
| .25 | curiosity_only | 62.0 | 7.5 | 47 | 0.88 | 13.1 |
| .25 | **fatigue_satiety** | **61.0** | **1.8** | **0** | **1.00** | **14.1** |
| .40 | always_explore | 240.0 | 239.9 | 4780 | 0.00 | 48.8 |
| .40 | energy_only | 75.0 | 15.6 | 0 | 0.33 | 16.6 |
| .40 | curiosity_only | 62.0 | 7.3 | 42 | 0.88 | 13.1 |
| .40 | **fatigue_satiety** | **62.0** | **1.4** | **0** | **0.78** | **14.1** |
| .60 | always_explore | 240.0 | 239.0 | 4760 | 0.00 | 48.8 |
| .60 | energy_only | 75.8 | 16.9 | 0 | 0.34 | 16.4 |
| .60 | curiosity_only | 62.0 | 6.5 | 22 | 0.88 | 13.1 |
| .60 | **fatigue_satiety** | **62.0** | **1.2** | **0** | **0.88** | **13.6** |
| .80 | always_explore | 240.0 | 237.9 | 4740 | 0.00 | 48.8 |
| .80 | energy_only | 76.5 | 16.2 | 0 | 0.33 | 16.0 |
| .80 | curiosity_only | 62.0 | 1.5 | 0 | 0.88 | 13.1 |
| .80 | **fatigue_satiety** | **62.0** | **0.3** | **0** | **0.88** | **13.1** |

## 解读（仅玩具）

- 在初能量.15–.80五个工况：双门始终**0崩溃、低能步0.3–1.8**；只守能量不崩但低能步15.6–16.9（长期低能量/终能量.33–.34）；只守饱足在初能量≤.60仍偶发崩溃22–62步；always-explore每工况崩4740–4800步。
- **优势有边界**：初能量.80时curiosity_only也0崩溃（低能1.5步，终能量.88），与双门终能量/新奇一样，只是低能步稍多（双门.3）；高初能量时curiosity-only的崩风险显著缩小，不能宣称双门在所有工况都大幅占优。
- 仍玩具/手选参数/单一环境/均匀噪声，不能作部署阈值或她本人真实内驱/体验证据；仅支持“疲劳能量护栏与好奇饱足是不同约束”的机制假说。

## P2持续稳定快照（10:48:42–51，与玩具分开）

- 第五轮重启后P2 child PID31720：WS **155–156.2MB**、Private **916.1–916.6MB**、OS可用20.63–20.64GB稳定、CPU约1.0s/3s≈0.3核；alert green、diskfree20.80GB。
- health ok/age2.0s/errors0/modules_ok true；active空、goal_total75、gate no_recent、blocked=memory_goal_fallback_disabled；recalls0/archive_recalls0、evicted1158不变、memory_reinforcements1653、turns4仅seed heard、last_output空、last_recall空、goal_history0。
- archive4.9276GiB mtime10:27:59、index42B mtime10:46:11；日志启动段104行：quiet_suppressed12、framework_expression0；无新输出/turns增。
- 这说明archive尾读根因修复+总静默闸在约2分钟后仍稳定；真实用户消息回复窗口未测；旧archive/备份仍在，未新改活体。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_exploration_fatigue_research.py   # 6组全过
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
