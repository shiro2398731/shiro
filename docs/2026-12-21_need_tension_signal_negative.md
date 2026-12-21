# 阶段II·第99轮 S2-96：第三信号“休息时张力净涨幅”负结果与边界（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。`need_priority_research.py`新增实验策略`adaptive_ratio_tension`与`rest_tension_ema`；`tests/test_need_priority_research.py` 7组全过（新增负结果/代价测试）。20 seeds×300步。

## 机制

- 新观测：每次休息时记录张力净变化 `observed_tension=clamp(-.10,.15,休息后T−休息前T)`，`rest_tension_ema=.85*ema+.15*observed`（初值0）。
- `adaptive_ratio_tension`：在`adaptive_ratio`的耗能/恢复比override上，再加 `2.0*max(0,rest_tension_ema−.008)`，仍clamp[.18,.42]；即“休息都压不住张力”时把安全floor提前，先补能量再安抚。
- 测试：harsh_tension工况rest_tension_ema约.0397（确实观察到休息时张力仍上升）；但效果为负结果/小代价（见下）。

## 结果（20 seeds均值）

| 工况 | 策略 | 终张力 | 低能步 | 高张力步 | 未满足积分 | 崩溃 | rest_tension_ema |
|---|---|---:|---:|---:|---:|---:|---:|
| harsh_tension (drift_t.05/rest_t.01/soothe_t.20) | adaptive_ratio | .310 | .40 | .15 | .0586 | 0 | .0397 |
| harsh_tension | **adaptive_ratio_tension** | **.310** | **.40** | **.15** | **.0586** | 0 | .0397 |
| scarce_tension (drift_e.035/drift_t.045/rest_e.11/soothe_e.07) | adaptive_ratio | .266 | .20 | **.15** | **.1287** | 0 | .0250 |
| scarce_tension | **adaptive_ratio_tension** | .266 | .20 | **.25** | **.1372** | 0 | .0250 |
| base | adaptive_ratio | .242 | .05 | .10 | .028 | 0 | ≈0 |
| base | adaptive_ratio_tension | .242 | .05 | .10 | .028 | 0 | ≈0 |

- **负结果**：虽然第三信号在harsh_tension能读到rest_tension_ema=.0397，且加入后override应提高，但低能步仍.40、高张力步.15、未满足.0586，与不加完全相同；说明在这个仿真里提前休息/提高能量floor并不能打断“高张力→频繁安抚耗能→能量低”的循环（休息对张力缓解.01太小，问题不是低能量本身能解决的，或该干预点无效）。
- **小代价**：scarce_tension高张力步.15→.25、未满足.1287→.1372；base不受影响（ema≈0）。
- 结论：不能因为“多一个信号”就说它更好；第三信号这个设计在当前玩具里没有正向证据，保留为实验策略与负结果记录，不能当候选推荐/部署。后续若继续，可能需要不同干预（例如张力的替代缓解/降低安抚耗能/降低张力累积），而不是继续调高能量安全floor；或做张力缓解成本的自适应学习，另行隔离评估。

## P2只读简查（10:54:46）

- child PID31720 WS0.16GB、OS可用20.62GB、alert green；health `ok=true/age1.7s/errors0/modules_ok=true`、active空。
- `dialogue_memory`1400B、turns4仅seed heard、evicted1158不变、memory_reinforcements1653；recalls0/archive0、last_output=""；archive mtime10:27:59、index42B mtime10:46:11不动。根因修复+静默闸持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_need_priority_research.py   # 7组全过
```
