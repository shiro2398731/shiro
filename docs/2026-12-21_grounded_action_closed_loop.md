# 阶段II·第163轮 S2-160：状态→动作纯代理的闭环玩具——危险升→探索降/安全探与回避升；伤害后下一步不再冒险；换词整条轨迹相同（隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/非语言表达证据。`grounded_action_research.py`新增`simulate_grounded_loop`、`summarize_grounded_loop`、`grounded_loop_danger_sweep`；`tests/test_grounded_action_research.py` 5组全过（新增闭环调节/伤害后切换与100新seed危险扫描测试）。utterance在`state_to_action`中故意忽略，**所有“换词不变”均为构造性接口测试，不是现实证据**。

## 闭环玩具机制

- 初始E=.80,F=.10,C=.60,caution=0；每步先好奇漂移C+=.025；动作由`state_to_action(BodyState(E,F,C,caution), utterance)`选择（rest_collapsed/rest/avoid/safe_probe/explore）。
- 动作反馈：rest：E+.12,F−.03,C+.01,caution−.003；avoid：E+.02,F−.02,C+.01,caution−.002；safe_probe：E−.045,C−.09,F−.01,caution−.003,novelty+safe_novelty(.12)；explore：E−.06,C−.22,F−.01；随后Bernoulli(p_harm)决定伤害——伤害：E−.08,F+.32,caution+.15(cap.5),novelty+.15；无伤：caution−.02,novelty+.35。
- 无学习/无语言/无LLM；全部常数手选，只为闭环边界演示。

## 结果（100个新seed1000–1099×400步；各p_harm）

| p_harm | novelty | harms | 高F步 | 低能步 | unmet | rests | avoids | explores | safe_probes | final caution | crashes |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| .20 | 18.942 | 11.00 | .01 | 0 | 0.0 | 247.99 | 77.60 | 53.10 | 21.31 | .253 | 0 |
| .45 | 16.630 | 14.76 | .24 | 0 | .002 | 106.11 | 192.52 | 32.25 | 69.12 | .430 | 0 |
| .70 | 15.617 | 16.55 | .55 | 0 | .005 | 48.69 | 238.61 | 23.49 | 89.21 | .462 | 0 |

- 危险升（.20→.45→.70）：explores 53.10→32.25→23.49严格降；safe_probes 21.31→69.12→89.21严格升；avoids 77.60→192.52→238.61严格升；rests 247.99→106.11→48.69严格降；novelty 18.94→16.63→15.62严格降；harms 11.00→14.76→16.55严格升；final caution .253→.430→.462严格升；所有低能步0、高F<1、unmet≤.005、crashes0。→玩具里随危险升高，行为组合向cautious/safe/avoid偏移，但探索没有归零、能量未崩。
- **伤害后切换**：100新seed里所有伤害步的下一步动作从未是`explore`，只落在{avoid,safe_probe,rest,rest_collapsed}且至少两种；说明状态更新（F+.32/caution+.15/E−.08）经纯函数即时改变动作类别，而不需要语言提醒。注意这是手写动力学的必然结果，不是她真的会这样。
- **词标签不变**：同seed5跑120步，utterance="好害怕" vs "出去玩吧"的整个轨迹dict完全相同（动作序列/伤害步/数值/汇总）；是构造性测试（函数故意扔掉utterance）。**不证明活P2不碎片复述/由身体驱动/有情绪**。
- 测试5组：静态动作/驱动、闭环调节/伤害后非explore/换词同轨迹、100新seed危险单调且低能0/高F<1/unmet<.02/无崩、复现；全过。
- 局限：构造玩具/手选阈值与动力学/0–1标量/独立伯努利伤害/无学习/无真实延迟、关系、语言；不能说明真实内驱/主观体验/活P2行为；未接活P2/未进任务头/前端/无LLM；不是StageII完成或可部署候选。

## 审计（12:17:17）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.61GB、C盘free19.37GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push上轮`58f8208`已成功上远端。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 5组全过
```
