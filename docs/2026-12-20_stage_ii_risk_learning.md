# 阶段II·第21轮 S2-20：风险学习——“吃一堑长一智”还是“一次受伤永远缩”？（玩具候选）

> 玩具模型，不是活P2；无字/LLM。S2-19里risk_aware受伤就永远停；本轮让环境**先危险后安全**（前80步env=-.8/试探伤害率.6，之后env=+.8/伤害率0），比较：
- **naive**：试探上限8次，不看受伤；试满就再也不能试。
- **risk_aware_stop**：第一次受伤后永远停止试探（安全警觉但僵）。
- **risk_learner**：受伤抬高“试探风险预期”（risk_belief），风险预期随时间衰减（decay），低于阈值.45且能量>.35才再试；再试可能受伤、也可能发现安全。

## 方法

`instinct_research.simulate_risk_learning(strategy, seed, steps=200, switch_step=80, env_danger=-.8, env_safe=.8, injury_prob=.6, risk_threshold=.45, risk_decay=.005)`：
- 初始环境信念-.4、照看者+1、energy.8/tension.2/growth.2；A/B随机与GrowthNeed同前。
- 试探：energy-.02/tension+.02；危险期以.6概率受伤(energy-.30/tension+.40)；观察env_truth+U(-.25,.25)，env_belief +=.2*(obs-belief)。
- risk_learner：每次试探前要求energy>.35且risk_belief<.45；受伤时risk_belief+=.5*(1-risk_belief)，安全试探时risk_belief+=.2*(0-risk_belief)；每步risk_belief*=(1-.005)。
- 50seeds×200步；无字/LLM。

## 结果（50seeds mean；默认decay=.005）

| 策略 | 试探数 | 总受伤数 | 危险期/安全期受伤 | 注意探索步 | 最终环境信念 | 最终风险信念 | 最低能量 |
|---|---:|---:|---:|---:|---:|---:|---:|
| naive | 8.0 | **4.86** | 4.86/0 | **0** | -.736 | .277 | 0.0 |
| risk_aware_stop | 1.62 | **1.0** | 1.0/0 | 0 | -.511 | .184 | .38 |
| **risk_learner** | **6.46** | **2.0** | 2.0/0 | **6.84** | **+.092** | .144 | .38 |

- **naive**：危险期受伤4.86次（能量见底0），把8次试探用完；等环境变安全时已经不能/不敢再试，环境信念仍-.74，探索0。
- **risk_aware_stop**：只受1次伤就永久停，最安全，但环境后来变好也永远不知道（信念-.51、探索0）——死守过去。
- **risk_learner**：受伤2次（比naive少一半多）、在安全期能重新试探并发现环境已变好（环境信念+.09），重新探索6.84步、0安全期受伤。**比两极端都更有适应性**，但并非免费：危险期仍会再受2次伤。
- risk_decay敏感性（30seeds）：.002→试3.4/伤2/探索0（太慢错过安全期）；.005→伤2/探索6.84（默认）；.01→伤3/探索7.77；.015→伤4/探索7.93；.03→伤6.17/探索8.87。**衰减越快越敢再试、受伤越多；越慢越安全、越可能错过变化**。参数手选，无普适最优。

## 能说明/不能说明

**能说明**：给风险预期加一个会衰减的记忆，可在“受伤警觉”和“环境好转时重新试探”之间取得一个比“永远缩”/“无脑试”更灵活的折中；玩具里验证了风险记忆/再试机制。

**不能说明**：
- 不是活P2证据；没有真实疼痛/创伤；不证明她会“吃一堑长一智”或有勇气/恐惧主观体验。
- 环境truth flip是剧本设置的；伤害仅energy/tension，不是创伤记忆；没有个体差异/多线索/社交风险；参数手选；risk_learner仍会受伤。
- 未接Stream/记忆/语言；不能回答“你感觉还好吗”。

## 下一步候选

- S2-21：把受伤做成**回避线索记忆**（同一线索+情景下次直接回避），或把候选接临时Stream副本做真实身体影子。仍隔离、不接活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 18组全过
.\.venv\Scripts\python.exe tools\stage_ii_risk_learning.py
```
结果JSON：`data/experiments/stage_ii_risk_learning_results.json`（不入git）。
