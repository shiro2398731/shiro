# 阶段II·第108轮 S2-105：100个全新seed（1000–1099）大样本验证 + 95%CI（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。新增`tools/stage_ii_large_validation.py`（输出`data/experiments/stage_ii_large_validation.json`）与`tests/test_large_validation.py` 2组全过。100 seeds×各任务，全新seed未用于调参；CI为均值±1.96*sd/sqrt(n)。

## 1. 探索疲劳/饱足（100 seeds，240步/seed）

| 策略 | 平均低能步 [95%CI] | 崩溃总步(100seeds) | 平均终能量 |
|---|---:|---:|---:|
| always_explore | 240.0 [240.0,240.0] | 23927 | 0.00 |
| energy_only | 15.63 [14.97,16.29] | 0 | 0.34 |
| curiosity_only | 7.52 [7.18,7.86] | 232 | 0.88 |
| **fatigue_satiety** | **1.89 [1.65,2.13]** | **0** | **1.00** |

→ 双门低能步的95%CI上限2.13 < energy_only下限14.97 < curiosity_only下限7.18，方向与幅度稳定；energy_only不崩但终能量低；curiosity_only偶发崩232步/100seeds；always崩23927步。

## 2. 三需求仲裁基线（100 seeds）

| 策略 | 终张力均值 [95%CI] | 平均低能步 | 未满足积分均值 |
|---|---:|---:|---:|
| fixed | .532 [.517,.546] | 0.00 | .199 |
| urgency | .263 [.248,.278] | 0.13 | .019 |
| adaptive_ratio | .263 [.248,.278] | 0.12 | .019 |

→ urgency/adaptive_ratio的终张力CI上限.278 < fixed下限.517；未满足.019 vs .199；但低能步0→.12–.13的小代价稳定存在。全部crash均值0（测试已断言）。

## 3. 陈旧bonus缓解效率（learn_window_stale，K3/eps.12/w.15，100 seeds，400步）

| 条件 | 平均重/轻 | 后半重/轻 | 平均终能量/终张力/低能步 | 崩溃总步 |
|---|---:|---:|---|---:|
| 静态A | 6.4 / 77.9 | — | .98/.24/.05 | 0 |
| 静态B | 52.9 / 4.5 | — | .97/.17/.03 | 0 |
| A→B | 29.1 / 42.7 | **25.4 / 3.9** | .98/.17/.05 | 0 |
| B→A | 33.9 / 34.4 | **7.1 / 31.7** | .97/.22/.03 | 0 |

→ 静态选择、A→B、B→A双向反转方向在100个新seed上全部复现；B→A后半轻31.7 vs重7.1（明显转过来，终张力.22、低能.03、无崩）；A→B后重25.4/轻3.9。之前20seed的一些具体数字略变（如B→A低能.03 vs原集.05），但方向/量级稳定。

## 结论/边界

- 三个主要玩具候选（疲劳+饱足探索、紧迫度仲裁、陈旧bonus缓解效率反转）在100个全新seed上方向与量级复现，CI分离支持“不是小样本偶然”。
- 仍只是玩具：固定参数/单一或少数压力工况/无真实身体/无多需要耦合/无长期漂移/无高风险；高张力/未满足在缓解实验中常触顶0；手选K/eps/w，不能作真实部署值或她本人内驱/主观体验证据；未接活P2/未调LLM。
- 100seed工具运行约1秒，已纳入版本库；输出JSON在data/experiments（不入git）。
- 下一步可做：多需要联合（energy+tension+curiosity+safety）玩具、不同参数随机化/长程压力、或只读观察真实输入响应；仍遵守“隔离/玩具证据≠活P2本能证据”。

## P2只读简查（11:05:50）

- child PID31720 WS0.16GB/OS可用20.64GB/alert green；health ok/age1.4s/errors0/modules_ok true、active空；turns4仅seed heard、evicted1158不变、recalls0/archive0、last_output空；archive mtime10:27:59、index42B mtime10:46:11不动。根因修复+静默闸持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_large_validation.py
.\.venv\Scripts\python.exe tests\test_large_validation.py   # 2组全过
```
