# 阶段II·第104轮 S2-101：陈旧动作探索bonus——双向环境反转都能学回来（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。`relief_efficiency_research.py`新增`learn_window_stale`（滑动窗口均值+陈旧性bonus）；`tests/test_relief_efficiency_research.py` 5组全过（新增双向反转测试）。20 seeds×400步，第200步反转；候选参数K=3、explore_prob=.12、staleness_weight=.15。

## 机制

- 在`learn_window`（最近K3次效率均值+12%随机探索）基础上，记录`reliefs_since_heavy/light`（距上次用该动作经过几次安抚）；选择评分：
  `score(heavy)=mean(window_heavy)+0.15*reliefs_since_heavy`，light同理，取高者。
- 动机：环境B→A时轻安抚很久没被试，旧窗口均值可能过时；被冷落越久，给一点“去复测它”的bonus，避免被旧偏好永久锁死。仍只用数值历史/动作后果，无词/无LLM。

## 结果（20 seeds均值，w=.15）

| 条件 | 前半重/轻 | 后半重/轻 | 期末效率H/L | 终能量 | 终张力 | 低能步 | 崩溃 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 静态A | 6.4 / 78.15 | — | 4.0 / **10.0** | .96 | .21 | 0 | 0 |
| 静态B | 53.4 / 4.15 | — | **10.67** / 2.0 | .95 | .13 | .05 | 0 |
| A→B | 3.95 / 38.65 | **25.40 / 3.60** | **10.67 / 2.67** | .96 | .17 | 0 | 0 |
| B→A | 27.0 / 2.65 | **6.30 / 32.75** | 4.0 / **10.0** | .99 | .26 | .05 | 0 |

- 静态A/B选对不变；A→B干净反转（后重25.4/轻3.6、effH10.67>L2.67、低能0/能量.96/张力.17）。
- **B→A也真正反转过来了**：前半重27/轻2.65，后半重6.3/轻32.75；期末effL10>effH4。对照：plain learn后半重26.25/轻1.1锁死；window（无陈旧bonus）后半重18.35/轻13.5且张力.24、能量.97。
- 代价：B→A终张力.26略高于plain .197/window .24（轻安抚小步多次、更频繁使用）；终能量.99高于plain .961/window .97，低能.05、crash0。A→B未付额外明显代价（后重/轻更干净、张力.17）。
- 测试5组：静态偏好/效率、A→B反转、B→A反转（对比plain锁死）、张力/能量取舍、全部无崩，均通过；同seed可复现（前轮验证）。

## 边界/意义（仅玩具）

- 机制上：在“缓解效率学习”里加入**对久未尝试动作的复测bonus**能解决部分环境反转锁死；但权重.15、K3、eps.12均手选，单次反转、20seeds；仅0/1能量张力、上限效应（高张力/未满足0）；轻步频繁使用使平均张力略高，真实系统可能有更重要代价；未测多动作/成本连续变化/延迟后果/多需要；不能作部署值或她本人内驱/主观体验证据，未接活P2/未调LLM。

## P2只读简查（11:01:58）

- child PID31720 WS0.16GB/OS可用20.66GB/alert green；health ok/age1.2s/errors0/modules_ok true、active空；turns4仅seed heard、evicted1158不变、recalls0/archive0、last_output空；archive mtime10:27:59、index42B mtime10:46:11不动。根因修复+静默闸持续稳定；真实用户输入窗口未测；push重试仍失败，本地待推累积。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_relief_efficiency_research.py   # 5组全过
```
