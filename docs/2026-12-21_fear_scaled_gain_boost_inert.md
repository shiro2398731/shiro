# 阶段II·第252轮 S2-251：恐惧放大软增益（severe_fear_boost）——完全惰性/负结果：阈值.70以上按(fear−.70)/.20放大gain，但boost 2/4/8/16对g3/g5×care.8/1.0在F=.90、F=.70、E=.15三情境下全部逐值等于boost0；原因：f≥.733时g3/g5的p_care已饱和、被照看一次fear−.12/.15直接跳过(.70,.733)边际带、未照看时动作把fear降到≤.70使boost=0——残尾诞生在fc .60–.73边际窗口，基于“远高于阈值的恐惧”自适应放大永远碰不到；需作用于阈值附近/漏求助后的紧迫升级，或静态高gain（已测有成本）；不推荐/默认0不变、40seed玩具

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。`grounded_action_research.py`新增参数`severe_fear_boost`（默认0，旧行为不变；仅severe_graded_soft：`fear_excess=clamp01((fear-0.70)/0.20)`, `effective_gain=severe_soft_gain*(1+boost*fear_excess)`）与`fear_boost_sweep`；`tests/test_grounded_action_research.py` **39组全过**（新增惰性负结果测试）。40 seeds×400步，p_harm=.45，均postcare30+harm30；情境F=.90 k30、F=.70 k30、E=.15 F=.70 k30；mode g3/g5 × care .8/1.0；boosts 0/2/4/8/16；全crash0、lowE0。utterance故意忽略（构造性）。

## 结果（40seeds均值；boosts 2/4/8/16全部与boost0逐值相同）

| 情境 | 模式 | harms | 高F均值 | cares | rests | 高F最大值 |
|---|---|---:|---:|---:|---:|---:|
| F=.90 k30 | g3 care.8 | 9.28 | 4.03 | 5.25 | 236.3 | 8 |
| F=.90 k30 | g3 care1.0 | 9.30 | 3.15 | 5.78 | 237.5 | 8 |
| F=.90 k30 | g5 care.8 | 9.35 | 3.02 | 5.83 | 238.2 | 8 |
| F=.90 k30 | g5 care1.0 | 9.38 | 2.35 | 6.15 | 239.2 | 4 |
| F=.70 k30 | g3 care.8 | 9.43 | .85 | 3.52 | 237.3 | 7 |
| F=.70 k30 | g3 care1.0 | 9.47 | .17 | 3.77 | 237.3 | 2 |
| F=.70 k30 | g5 care.8 | 9.43 | .15 | 4.03 | 239.4 | 1 |
| F=.70 k30 | g5 care1.0 | 9.45 | 0 | 4.17 | 239.2 | 0 |
| E=.15 F=.70 k30 | g3 care.8 | 9.72 | 3.17 | 3.65 | 234.3 | 5 |
| E=.15 F=.70 k30 | g3 care1.0 | 9.70 | 3.00 | 4.00 | 236.2 | 5 |
| E=.15 F=.70 k30 | g5 care.8 | 9.62 | 2.80 | 4.17 | 239.3 | 5 |
| E=.15 F=.70 k30 | g5 care1.0 | 9.57 | 2.58 | 4.33 | 240.3 | 5 |

（以上每行对boost=0/2/4/8/16完全相同；tests断言整个汇总dict逐值相等。）

## 为什么惰性（机制分析，仅玩具）

- `p_care = care * min(1, excess * effective_gain)`，其中`excess ≈ (fear+caution-0.60)/0.40`。
- 当fear≥.70时，即使caution=0，excess≥.25；g3×excess≥.75，g5×excess≥1.25→**g5已饱和p_care=care；g3虽在fear .70–.733未饱和，但boost在f=.70为0、下一动作（explore/safe−.01、rest−.03、care−.12）立刻把fear降到<.70（除非先被照看，而照看又会把fear−.12跳过该窗口）**。fear从.78（care一次后）再care到.66，或继续下降，**永远不会停在“fear>.70且未饱和”的小区间(.70,.733)**（g5在f>.733已饱和）。
- 因此本实现中boost在所有采样路径上从未改变p_care数值/随机阈值→输出逐值相同；这是**机制设计/状态窗口错配**，不是采样噪声。
- 残尾实际产生于照看阈值附近fc .60–.73的“边际窗口”：g3/g5在那里p_care<1，某次随机漏求助→高F尾部。要自适应处理它，boost必须作用于**阈值附近/漏求助后的紧迫升级**（例如连续漏求助后提高p_care/urgency escalation），或干脆用静态更高gain（g8/g12；已测有cares/rests成本、且F=.70白付）；基于“远高于阈值的恐惧”放大对这条路径无效。

## 结论与后续（仅玩具）

- **severe_fear_boost ≤16 在g3/g5 care.8/1.0 × F=.90/F=.70/E=.15 下完全惰性**——negative/inert finding，不推荐加入为候选；保留参数默认0仅作记录，旧行为/默认均未变。
- 该负结果给出明确设计线索：若要“状态自适应省钱”，应把自适应用于**边际窗口/漏求助持续性**（如persistence/urgency escalation），而不是高恐值本身（高恐段已被excess饱和或直接被care跳过）。
- 局限：40seed草稿、手写阈值/概率/反馈/0–1标量、固定p_harm=.45/postcare30+harm30、仅3情境×g3/g5×care.8/1.0；未测试fear阈值.60等其他boost定义；无真实内稳态/关系/信任学习；**不是真实依恋/照看剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。初始care0.8/gain默认/k默认0未变；39组grounded测试全过。

## P2审计（15:35:29）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.19GB、C盘free18.30GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`f965fe2`/`fa87ebf`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 39组全过
```
