# 阶段II·第109轮 S2-106：不可预测随机切换长程（2000步）——陈旧bonus优势与代价（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。`relief_efficiency_research.py`新增`simulate_random_switch`；新增`tools/stage_ii_random_switch.py`、`tests/test_random_switch_validation.py`（1组测试通过）。20 seeds×2000步；每段随机40–100步、A/B交替；burn-in前300步不计选错；候选参数learn_window/window_stale沿用K=3、eps=.12、w=.15（learn为EMA+6%探索）。

## 结果（20seeds均值；burn-in后“选错低效安抚”比例）

| 策略 | 选错比例 | burn后安抚次数 | 终能量 | 终张力 | 低能/高张力/未满足 | 崩溃 | 重/轻安抚 |
|---|---:|---:|---:|---:|---|---:|---:|
| learn（EMA+6%探） | .481 | 248.75 | .969 | .205 | 0/0/0 | 0 | 233.3 / 67.8 |
| learn_window（K3+12%） | .420 | 257.45 | .977 | .207 | 0/0/0 | 0 | 218.3 / 90.7 |
| **learn_window_stale（K3+12%+陈旧bonus.15）** | **.331** | **274.70** | .963 | **.159** | 0/0/0 | 0 | 190.7 / 136.9 |

- 在随机切换的2000步长程里，陈旧bonus的选错率最低（.331 < window .420 < learn .481；相对plain降约31%），终张力也最低(.159 vs .205/.207)；全部无崩、低能/高张力/未满足0、终能量≥.96。
- **代价**：burn后安抚次数最多（274.7 vs 248.8/257.4，更爱复测/更多动作）、终能量.963略低于window .977/learn .969；即用更多尝试换更低选错率/张力，不是全面碾压。
- **局限**：即使最优stale仍有约33%选错——远未根治不可预测切换；更偏爱轻安抚（总轻136.9 vs plain67.8），固定参数/二值环境/随机段长范围有限/20seeds且此玩具低能/高张力上限为0；未测多动作/延迟后果/长程疲劳/随机成本连续漂移；不能当部署值或她本人内驱/体验证据。固定seed可复现（测试含seed=3,600步日志相等）。

## P2只读简查（11:06:54）

- child PID31720 WS0.16GB/OS可用20.64GB/alert green；health ok/age1.5s/errors0/modules_ok true、active空；turns4仅seed heard、evicted1158不变、recalls0/archive0、last_output空；archive mtime10:27:59、index42B mtime10:46:11不动。根因修复+静默闸持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_random_switch.py
.\.venv\Scripts\python.exe tests\test_random_switch_validation.py
```
