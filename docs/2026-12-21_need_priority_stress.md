# 阶段II·第96轮 S2-93：三需求紧迫度仲裁的压力工况与安全override敏感性（隔离玩具；不接活P2）

> 隔离玩具仿真；无LLM/不接活P2/非她本人内驱证据。`need_priority_research.py`参数化drift/cost/recovery和`safety_override`；`tests/test_need_priority_research.py` 4组全过（新增压力/override敏感性）。每工况20 seeds×300步、随机初值、相同漂移噪声±.01。

## 压力工况结果（scarce+tension：drift_e=.035（原.02）、drift_t=.045（原.02）、rest_e=.11（原.18）、soothe_e=.07（原.05），其余同默认；阈值fixed .35/.65/.45，urgency override .18）

| 指标 | fixed | urgency(.18) |
|---|---:|---:|
| 平均终能量 | .899 | .885 |
| 平均终张力 | .594 | **.266** |
| 高张力步均值(T≥.80) | .30 | **.10** |
| 低能步均值(E≤.20) | **.05** | **2.00** |
| 总崩溃步 | 0 | 0 |
| 未满足需求积分 | .719 | **.053** |
| 平均探索/休息/安抚动作 | 42.55/206.65/50.8 | 42.95/204.65/52.4 |

- 紧迫度加权在稀缺+高张力下仍大幅降终张力/未满足，但**低能步从.05升到2.0（40倍）**：它更常用安抚/探索而不是提前休息；低energy安全override只在E<.18触发太晚。→资源稀缺时“灵巧平衡”可能牺牲能量安全；不能说urgency全面更优。

## 安全override阈值敏感性（urgency，稀缺+高张力工况）

| override阈值 | 低能步均值 | 高张力步均值 | 未满足积分 | 总崩溃 |
|---:|---:|---:|---:|---:|
| .18 | 2.00 | .10 | .053 | 0 |
| .30 | .80 | .15 | .096 | 0 |
| .35 | .10 | .30 | .150 | 0 |
| .40 | .00 | .55 | .215 | 0 |

- 提前休息(override↑)大幅降低能步(2.0→0)，但高张力步(.10→.55)/未满足(.053→.215)上升——**安全与需求缓解的取舍曲线，不是越高越好/无唯一最优**；不同环境需要不同阈值。
- 其他工况草稿（同20seeds，供参考）：base urgency低能.05/T.24 vs fixed低能0/T.58；scarce_rest urgency低能.9 vs fixed.05；high_cost urgency低能1.1 vs fixed.3；harsh_tension urgency低能.45/T.31/unmet.05 vs fixed低能0/T.63/unmet.78；所有工况crash0。共同模式：urgency降张力/未满足，但资源稀缺/成本高时低能步更高。
- 仍玩具/手选参数/温和至中等压力、未测真实高风险/长期压力；不能作部署推荐或她本人内驱/主观体验证据。后续可考虑自适应安全阈值（根据恢复率/成本调整override）作为新候选，需另行测试。

## P2只读简查（10:50:41）

- child PID31720 WS0.15GB/OS可用20.62GB/alert green；health ok/age1.6s/errors0/modules_ok true、active空；`dialogue_memory`1400B/turns4仅seed heard/evicted1158；idx42B mtime10:46:11、archive mtime10:27:59未变；recalls0/archive0、last_output空。稳定；未改活P2/无LLM；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_need_priority_research.py   # 4组全过
```
