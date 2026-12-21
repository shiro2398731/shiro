# 阶段II·第223轮 S2-222：保护窗k30尾部风险的100新seed正式复核——最坏伤害尾部确被压低（hard k30 harms max12<nocare16/k0 20；g3 k30 max12<k016；g1 k30 max13）；高F尾：hard k30 max2、g3 k30 p903但max9残尾、g1 k30 max10；safe探最坏min66/62/62>nocare51（k0仅31/37）；cares尾max21/17/15<k0 42/35；novelty近等：hard k30中位/p90比nocare略低~.1（min15.78>15.63），g3/g1中位/p90≈nocare（修正“不降”为“近等、hard略低.1但最坏min更高”）；代价仍是更多休息/更少探索；40→100seed方向复现

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。新增`tools/stage_ii_protection_tail_validation.py`（输出`data/experiments/stage_ii_protection_tail_validation.json`）与`tests/test_severe_protection_tail_validation.py`（3组全过）；suite扩57文件。100个新seed（1000–1099）×400步，p_harm=.45，F=.70；nocare/hard k0/k30/g3 k0/k30/g1 k30；每seed统计median/p90/min/max；全crash0、lowE0。

## 每seed分布（100seeds）

| 策略 | harms 中位/p90/最大（均值） | 高F步 中位/p90/最大（均值） | unmet 中位/p90/最大 | cares 中位/p90/最大 | safe探 最小/中位/p90 | novelty 中位/p90/min |
|---|---|---|---|---|---|---|
| nocare | 14 / 15 / 16 (13.87) | 14 / 16 / 16 (11.05) | .88 / .92 / .92 | 0 / 0 / 0 | 51 / 74 / 85 | 16.64 / 17.20 / 15.63 |
| hard k0 | 17 / 19 / 20 (17.50) | 1 / 3 / 6 (1.28) | .10 / .21 / .34 | 33 / 38 / 42 | 31 / 52 / 62 | 16.20 / 16.88 / 15.01 |
| **hard k30** | **11 / 12 / 12** (11.06) | **0 / 1 / 2** (.29) | **0 / .09 / .17** | 14 / 18.1 / 21 | **66** / 89 / 101.1 | 16.53 / 17.10 / 15.78 |
| g3 k0 | 17 / 18 / 19 (16.73) | 1 / 4 / 10 (1.86) | .10 / .31 / .54 | 26 / 32 / 35 | 37 / 56 / 66 | 16.26 / 17.12 / 15.01 |
| **g3 k30** | **11 / 12 / 12** (11.24) | **0 / 3 / 9** (.94) | **0 / .24 / .53** | 12 / 16 / 17 | **62** / 87.5 / 100 | 16.63 / 17.19 / 15.68 |
| **g1 k30** | **11.5 / 12 / 13** (11.45) | **3 / 9 / 10** (3.96) | .24 / .53 / .72 | 9 / 12 / 15 | **62** / 85.5 / 99.1 | 16.64 / 17.16 / 15.70 |

## 解读（仅玩具）

- **最坏伤害尾部确被压低（100seed复现）**：hard k30 harms中位17→11、p9019→12、max20→**12**（nocare max16）；g3 k30 17→11、max19→12；g1 k30 11.5/12/13。三个k30最坏run≤13伤害<nocare16、远低于k0的19–20——不是40seed一次抽样。
- **高F尾部**：hard k30中位1→0、p903→1、max6→**2**（nocare max16）；g3 k30中位1→0、p904→3，但**max9**（k0 g3 max10、略降1）仍为残尾，远高于hard k30 max2（概率性求助少数run残留更多高F）；g1 k30中位3/p909/max10<nocare16，但残余尾部比hard/g3重（照看强度低）。
- **unmet/cares/safe尾部**：hard k30 unmet max.17<no-care.92/k0 .34；cares尾max21/17/15远低于k0 42/35（更少伤害触发照看，不是靠更多照看）；safe探最坏min66/62/62>nocare51（k0仅31/37）且p90~99–101>85——k30把保护探兜底抬高。
- **novelty修正为近等而非严格不降（100seed）**：hard k30中位16.53/p9017.10分别比nocare16.64/17.20低约.10（40seed曾略高16.73>16.68，未复现严格不降）；但hard k30最坏min15.78>nocare15.63。g3 k30中位16.63≈16.64/p9017.19≈17.20/min15.68>15.63；g1 k30中位16.64≈/p9017.16≈17.20/min15.70>15.63。→**novelty中位/p90基本持平（hard k30略低.1），最坏novelty min都比nocare高**；40seed的“不降”说法应改为“近等、hard k30中位/p90最多低~.1、最坏min更高”。
- **结论（仅玩具）**：保护窗k30尾部好处在100seed复现——最坏harms/高F/safe探/cares尾部都明显优于nocare或k0，novelty尾部大致保平（hard k30中位略低.1）；但g3/g1仍有高F残尾（max9/10），不能把均值≈当尾部≈；代价仍是更多rests/更少risky explores（S2-216/219，尾部表未含），且g3 k30高F max9说明保护窗+概率照看不能清除全部最坏高F。无免费/无统治最优；40seed草稿→100seed方向复现。
- 局限：手写阈值/概率/反馈/0–1标量、固定p_harm=.45、F=.70、合成100seed、尾部p90线性插值；无真实信任学习/关系/内稳态；**不是真实依恋/照看剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。默认k=0未变；测试3组全过。

## P2审计（14:22:34）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.10GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_protection_tail_validation.py
.\.venv\Scripts\python.exe tests\test_severe_protection_tail_validation.py   # 3组全过
```
