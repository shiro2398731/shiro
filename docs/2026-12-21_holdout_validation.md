# 阶段II·第107轮 S2-104：留出seed（100–119）复核——方向多复现，幅度与组合有种子依赖（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。新增`tools/stage_ii_holdout_validation.py`（输出`data/experiments/stage_ii_holdout_validation.json`）与`tests/test_holdout_validation.py` 2组全过。此前后续结果用seeds0–19；本轮用从未用的seeds100–119重跑关键方向，防止只对原seed过拟合。

## 1. 探索疲劳/饱足（20 seeds留出；240步）

| 策略 | 平均低能步 | 总崩溃 | 平均终能量 | 平均探索 | 平均新奇 |
|---|---:|---:|---:|---:|---:|
| always_explore | 240.0 | 4790 | 0.00 | 240.0 | 48.74 |
| energy_only | 14.85 | 0 | 0.31 | 75.1 | 16.89 |
| curiosity_only | 8.35 | **52** | 0.88 | 62.0 | 13.09 |
| **fatigue_satiety** | **1.70** | **0** | **1.00** | 61.0 | 13.99 |

→ 方向完全复现（双门低能最少/无崩；energy-only终能量低；curiosity-only偶崩；always崩）。

## 2. 三需求仲裁基线与harsh消融（seeds100–119）

- base：fixed T.53/lowE0/unmet.19；urgency T.26/lowE.20/unmet.03；adaptive_ratio T.26/lowE.15/unmet.04；全崩0，方向复现（urgency/adaptive_ratio大降张力/未满足，small低能代价）。T.161→.231等原集数字不再逐一重述；此处为留出。
- harsh_tension消融（全crash0，均值）：fixed T.576/lowE0/highT.10/unmet.794；urgency T.345/lowE.40/highT.10/unmet.062；urgency(.35)低能0/highT.30/unmet.112；**stronger_soothe** T.264/lowE.15/highT.05/unmet.044；**rest_more_relief** T.278/lowE.20/highT.05/unmet.054；**slower_drift** T.325/lowE.15/highT.05/unmet.045——这三项稳健改善再现。
- **种子/组合提醒**：
  - cheaper_soothe留出仅把低能.40→.35（原集.45→.10），方向仍改善但幅度小很多；
  - cheap_plus_rest_relief留出低能.35，**反而差于单rest_more_relief的.20**（原集cheap+rest .10 vs rest .35，看起来叠加）；说明“降安抚耗能+休息解张力”的组合收益不稳健、非可加，不能拿原集数字当结论。

## 3. 陈旧bonus缓解效率（learn_window_stale，K3/eps.12/w.15；留出）

| 条件 | 重/轻或后半重/轻 | 期末效率H/L | 终能量 | 终张力 | 低能步 | 崩溃 |
|---|---|---|---:|---:|---:|---:|
| 静态A | 重6.15/轻78.1 | 4.0/10.0 | .98 | .24 | .05 | 0 |
| 静态B | 重53.1/轻4.0 | 10.67/2.0 | .98 | .18 | 0 | 0 |
| A→B后半 | **重25.1/轻3.95** | 10.67/2.13 | .98 | .18 | .05 | 0 |
| B→A后半 | **重8.0/轻30.5** | 4.0/10.0 | .97 | .24 | 0 | 0 |

→ 静态偏好、A→B、B→A双向反转、期末效率方向全部复现；B→A后轻30.5/重8.0（终张力.24略高、终能量.97/低能0/崩0），与S2-101一致。注意留出静态A低能.05而非原集0、原集B→A低能.05；小幅变化，不能按原集精确数字承诺。

## 结论/边界

- 关键机制方向在留出集复现：疲劳+饱足双约束、紧迫度/效率/消融的总体方向、陈旧bonus效率学习适应反转；不是只对seeds0–19过拟合。
- 但效应大小和组合收益对seed敏感（cheaper_soothe/cheap+rest等），不能把原集具体数字或最优组合当稳定结论；仍单一玩具、20seeds×2组（原/留出）、手选参数、上限效应、无真实延迟/多需要/长程压力；非她本人内驱或主观体验证据，未接活P2/未调LLM。

## P2只读简查（11:04:54）

- child PID31720 WS0.16GB/OS可用20.63GB/alert green；health ok/age1.5s/errors0/modules_ok true、active空；turns4仅seed heard、evicted1158不变、recalls0/archive0、last_output空；archive mtime10:27:59、index42B mtime10:46:11不动。根因修复+静默闸持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_holdout_validation.py
.\.venv\Scripts\python.exe tests\test_holdout_validation.py   # 2组全过
```
