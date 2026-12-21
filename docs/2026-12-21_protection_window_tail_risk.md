# 阶段II·第222轮 S2-221：保护窗k30的每seed尾部风险——不是均值假象：hard k30 harms max12<nocare15/k0 20、高F max1<nocare16/k0 5；g3 k30 harms max12<nocare15/k0 19、高F p90 5→3.1但max7仍与k0持平（残尾）；g1 k30 harms max12、高F max9；k30三模式novelty中位/p90不降、safe探最坏min55/55/60≥nocare54、cares尾max20/19/13<k0 43/37；但仍需多休息/少冒险探索（前一文档）；40seed草稿玩具

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。`grounded_action_research.py`新增`protection_window_tail_risk`；`tests/test_grounded_action_research.py` **29组全过**（新增k30尾部风险测试）。40 seeds×400步，p_harm=.45，F=.70；nocare/hard k0/k30/g3 k0/k30/g1 k30，每seed统计median/p90/min/max；全crash0、lowE0（均值验证见S2-216/217/219/220）。utterance故意忽略（构造性）。

## 每seed分布（40seeds，k=post_care_protect_steps）

| 策略 | harms 中位/p90/最大 | 高F步 中位/p90/最大 | unmet 中位/p90/最大 | cares 中位/p90/最大 | safe探 最小/中位/p90 | novelty 中位/p90/min |
|---|---|---|---|---|---|---|
| nocare | 14 / 15 / 15 | 7 / 16 / 16 | .39 / .92 / .92 | 0 / 0 / 0 | 54 / 72.5 / 87.1 | 16.68 / 17.29 / 15.7 |
| hard k0 | 18 / 19.1 / 20 | 1 / 2 / 5 | .03 / .14 / .37 | 31.5 / 40 / 43 | 32 / 49 / 65 | 16.22 / 16.91 / 15.0 |
| **hard k30** | **11 / 12 / 12** | **0 / 1 / 1** | **0 / .09 / .10** | 13 / 17.2 / 20 | **55** / 86.5 / 102.5 | 16.73 / 17.2 / 15.7 |
| g3 k0 | 17 / 18.1 / 19 | 1 / 5 / 7 | .10 / .35 / .40 | 27.5 / 33.1 / 37 | 37 / 54.5 / 69 | 16.26 / 16.98 / 15.2 |
| **g3 k30** | **11 / 12 / 12** | **0 / 3.1 / 7** | **0 / .25 / .40** | 11 / 16.1 / 19 | **60** / 82.5 / 100.1 | 16.65 / 17.27 / 15.7 |
| **g1 k30** | **12 / 12 / 12** | **2.5 / 7 / 9** | .20 / .39 / .50 | 9 / 11 / 13 | **55** / 83 / 101 | 16.75 / 17.27 / 15.7 |

（均值harms：13.82/17.60/10.90/16.93/11.15/11.53；均值高F：10.10/.95/.15/1.62/.85/3.30。）

## 解读（仅玩具）

- **k30真把最坏伤害尾部压到低于nocare**：hard harms中位18→11、p9019.1→12、max20→**12**（nocare max15）；g3 k30 harms17→11、max19→12<nocare15；g1 k30 harms15.78→median12/max12。三个k30模式最坏run都≤12伤害，优于无照看的15——不是只看平均。
- **高F尾部：hard k30最干净，g3留残尾，g1最薄缓解**：hard k30高F中位1→0、p902→1、max5→**1**（nocare max16）；g3 k30中位1→0、p905→3.1，但**max7与k0持平**（概率性求助的少数run仍残留更多高F；fail to fully clean），仍>hard k30 max1；g1 k30中位4.12→2.5、p907、max9<nocare16但>hard/g3的max，照看强度低故残余更多。unmet尾部同样hard k30 max.10最好、g3 .40、g1 .50、nocare .92。
- **novelty尾部没有变坏**：hard k30 median16.73>nocare16.68、p9017.2≈17.29、min15.7=nocare；g3 k30 16.65/17.27/15.7；g1 k30 16.75/17.27/15.7——k30把“更安全”不是靠牺牲新奇尾部换的；很可能是更多safe探/更少伤害的novelty抵消了explore减少。
- **safe探最坏底修复**：k0时hard/g3 safe探min32/37< nocare54；k30 min55/60≥nocare54，且p90 102.5/100.1/101远>87.1——k30不是单纯“更少动作”，而是更偏safe_probe。cares尾部降低（max20/19/13 vs k0 43/37，因更少伤害触发照看），不是靠打更多照看针。
- **代价仍在（不是尾部表格的指标）**：S2-216/219已显示k30 rests约翻倍/升高、risky explores下降（更多休息/保护探），尾部比较只说明“最坏run的harms/高F/safe探/新奇不被k30弄坏”；活动量/休息成本是另一条必须一起看的轴。**g3 k30虽safe/novelty好，但高F最坏7步的残尾不可忽略**；hard k30尾部最干净，g1 k30最省照看但残余高F尾部更重。没有免费/无统治最优——按最怕哪条尾部与能接受多少休息/少探索选。
- 局限：40seed草稿、手写阈值/概率/反馈/0–1标量、固定p_harm、尾部p90线性插值、无真实信任学习/关系/内稳态；**不是真实依恋/照看剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。默认k=0未变；29组grounded测试全过。

## P2审计（14:19:39）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用16.97GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 29组全过
```
