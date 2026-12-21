# 阶段II·第97轮 S2-94：按观察到的休息回能自适应安全override（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。`need_priority_research.py`新增`adaptive`策略和`rest_gain_ema/rest_gain_updates`（只在休息前E<.9、未被1.0截断时更新）；`tests/test_need_priority_research.py` 5组全过（新增自适应恢复测试）。

## 机制

- `adaptive`：先做urgency仲裁；但safety override不是常数，而是从实际休息经验估计：
  `rest_gain_ema ← .85*ema + .15*observed_gain`，observed=max(0,min(.25,休息后E−休息前E))，只在休息前E<.9时更新（避免满能量截断把它误学成“回能为0”）
  `override = clamp(.18 + 3.0*(.16 − rest_gain_ema), .18, .42)`，E<override→rest。初值ema.16。
- 设计动机：恢复差的环境应提前休息；恢复好的环境不必过度保守。只用数值历史和身体状态，不读词/无LLM。

## 20 seeds×300步草稿结果（关键工况）

| 工况 | 策略 | 平均终张力 | 低能步均值 | 高张力步均值 | 未满足积分 | 总崩溃 | ema均值 |
|---|---|---:|---:|---:|---:|---:|---:|
| base | fixed | .58 | 0 | 0 | .22 | 0 | — |
| base | urgency(.18) | .24 | .05 | .10 | .03 | 0 | — |
| base | **adaptive** | .24 | .05 | .10 | .03 | 0 | .148 |
| scarce_tension | fixed | .59 | .05 | .30 | .72 | 0 | — |
| scarce_tension | urgency(.18) | .27 | 2.00 | .10 | .05 | 0 | — |
| scarce_tension | urgency(.35固定) | .27 | .10 | .30 | .15 | 0 | — |
| scarce_tension | **adaptive** | .27 | **.75** | .10 | .08 | 0 | .075 |
| high_cost | urgency(.18) | .24 | 1.10 | .10 | .03 | 0 | — |
| high_cost | urgency(.35固定) | .24 | .45 | .20 | .06 | 0 | — |
| high_cost | **adaptive** | .24 | **1.10** | .10 | .03 | 0 | .150 |

（scarce_tension = drift_e.035/drift_t.045/rest_e.11/soothe_e.07；high_cost = explore_e.20/soothe_e.08/drift_e.03；各工况固定阈值与urgency全部crash0。）

## 解读

- **有效的部分**：EMA确实分出恢复率（base .148 vs scarce .075）；在poor-recovery+高张力工况，自适应把低能步从激进.18的2.0降到.75，远好于固定.18，但比固定保守.35（.10）仍差；高张力步保持.10（保守.35是.30），未满足积分.084（激进.053/保守.35 .15）——是偏激进的折中。
- **明确局限**：`adaptive`只学“休息回能”；在high_cost（行动耗能大、恢复率本身没变）工况ema=.150≈base，adaptive几乎等同urgency(.18)：低能步1.10，不解决高成本耗能问题（固定.35能把低能步降到.45）。高张力漂移工况同样不改善（恢复率正常但张力涨快，需监测张力/行动代价）。
- 因此自适应恢复率不是全面解；若继续，需要多信号自适应（同时追踪行动耗能/张力增速/恢复率），或保守安全floor与恢复学习结合；要额外隔离测试，不能直接上线/当部署值。
- 仍玩具/手选参数/中等压力/20seeds均无崩，不代表实际系统安全；非她本人体验/内驱证据。未调LLM/未接活P2。

## P2只读简查（10:51:31）

- child PID31720 WS0.15GB/OS可用20.60GB/alert green；health ok/age0.6s/errors0/modules_ok true、active空；turns4 seed heard、evicted1158、recalls0/archive0、last_output空；archive mtime10:27:59/index42B mtime10:46:11不动。根因修复+静默闸持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_need_priority_research.py   # 5组全过
```
