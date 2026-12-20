# 阶段II·第18轮 S2-17：冲突的安全线索——犹豫 vs 平均（玩具候选）

> 玩具模型，不是活P2；无字/LLM。S2-16里安全线索一致；本轮让照看者A=+1（安全），环境线索B=-0.4（轻度不安全）。冲突时，是犹豫/退回，还是把-0.4和+1平均成.3继续探索？

## 方法

`instinct_research.decide_under_safety_conflict(values, conflict_threshold=.5, approval_threshold=.2)`：
- 若max-min>.5且有一正一负 → **hesitate**；
- 平均≥.2且min≥0 → explore；平均≤-.2且max≤0 → avoid；否则 hesitate。

`simulate_conflict_exploration(strategy, seed, steps=240, caregiver=1.0, env=-.4)`：
- 状态energy.8/tension.2/growth.2；随机A/B同S2-15。
- conflict_aware：按上面决策，hesitate时选A休息（不探索）；explore时用成长门槛.2；avoid也选A。
- average_only：safety=mean(.3)，成长门槛=.8-.6*.3=.62；safety>.2→继续探索。
- 50seeds×240；无字/LLM。

## 决策表

| 线索值 | 决策 |
|---|---|
| [1.0, 1.0] | explore |
| [-1.0, -1.0] | avoid |
| [1.0, -0.4]（照看安全/环境轻危） | **hesitate** |
| [1.0, -1.0] | **hesitate** |
| [0.0, 0.0] | hesitate |
| [0.4, 0.2]（都安全、差异小） | explore |

## 环境结果（50seeds）

| 策略 | 决策/模式 | 探索步数/240 | 探索率 | 犹豫率 | 低能量步 | 均能量 | 最低能量 | 均张力 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **conflict_aware** | hesitate | **0** | 0% | 100% | 0 | .9996 | .861 | .00134 |
| average_only | 平均.3→explore | 5.0 | 2.08% | 0% | 0 | .9964 | .800 | .00963 |

- 冲突时“犹豫”候选：**完全不探索**（把不确定当不能走），能量最安全、张力最低；但若冲突长期存在，她会一直不动/错过机会。
- 平均候选：把+1和-.4平均成.3，继续探索约2%；这个玩具里没饿坏，但均值把危险信号冲淡了——真实世界可能因此走进不安全处。
- 两者都不存在能量崩；**冲突时“该不该先退一下”是价值选择**：保守（hesitate）vs 乐观平均（explore）。没有免费。
- 这也提醒：若以后接真实妈妈安全线索，不能把“妈妈在=安全”简单平均掉环境里的危险信号；要有冲突检测/退避。

## 能说明/不能说明

**能说明**：多线索安全冲突可用一个简单的“先犹豫”门控，避免把正负信号平均成继续冒险；也能显式展示hesitate与average-only的行为/安全取舍。

**不能说明**：
- 不是活P2证据；没有主观“犹豫/不安”；没有真实多线索知觉。
- 线索值/阈值/环境手选；没有冲突持续时间/重新评估/第三方线索；没有真实Stream/记忆；没有语言。
- hesitate=一直不动可能过保守；本轮没有测“犹豫后观察新证据再决定”或时间成本。

## 下一步候选

- S2-18：在冲突时加**观察/试探**（小步探索降低不确定性），而不是永远不动；或把安全/冲突模型接临时Stream（真实能量/张力/成长更新）做影子。仍不接活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 15组全过
.\.venv\Scripts\python.exe tools\stage_ii_safety_conflict.py
```
结果JSON：`data/experiments/stage_ii_safety_conflict_results.json`（不入git）。
