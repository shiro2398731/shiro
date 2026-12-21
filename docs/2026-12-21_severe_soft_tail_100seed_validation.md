# 阶段II·第215轮 S2-213：severe/soft尾部风险的100新seed正式复核——均值隐藏尾部取舍：g1砍高F尾部（中位14→5/p90 16→9/max16→11）但harms尾部+3（max16→19）；hard高F尾部最优（中位1/p90 3/max6）却harms/cares尾部最重（max20/42）；g3中位1≈hard但高F尾部更重（p90 4/max10 vs hard 3/6），harms/cares尾部较轻（p9018<19/max19<20/cares max35<42）；所有照看都降safe探最坏底；无统治最优/仅玩具

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。新增`tools/stage_ii_severe_soft_tail_validation.py`（输出`data/experiments/stage_ii_severe_soft_tail_validation.json`）与`tests/test_severe_soft_tail_validation.py`（3组全过）；suite扩55文件。100个新seed（1000–1099）×400步，p_harm=.45，F=.70；nocare/hard severe.8/soft g1/soft g3；每seed统计median/p90/min/max/mean（p90线性插值）；全crash0、lowE0。

## 每seed分布（100seeds）

| 策略 | harms 中位/p90/最大（均值） | 高F步 中位/p90/最大（均值） | unmet 中位/p90/最大 | cares 中位/p90/最大 | safe_probes 最小/中位/p90 |
|---|---|---|---|---|---|
| nocare | 14 / 15 / 16 (13.87) | 14 / 16 / 16 (11.05) | .88 / .92 / .92 | 0 / 0 / 0 | 51 / 74 / 85 |
| hard severe.8 | 17 / 19 / 20 (17.50) | **1 / 3 / 6** (1.28) | .10 / .21 / .34 | 33 / 38 / 42 | 31 / 52 / 62 |
| **soft g1** | 16 / 17 / 19 (15.76) | 5 / 9 / 11 (5.00) | .35 / .54 / .73 | 17 / 22 / 25 | **40** / 63 / 72 |
| **soft g3** | 17 / 18 / 19 (16.73) | 1 / 4 / 10 (1.86) | .10 / .31 / .54 | 26 / 32 / 35 | 37 / 56 / 66 |

（novelty中位/p90/min/max——nocare16.64/17.20/15.63/17.53；hard16.205/16.88/15.01/17.62；g1 16.365/17.19/15.11/17.63；g3 16.26/17.12/15.01/17.52。）

## 解读（仅玩具）

- **g1：砍高F尾部但harms尾部+≈3**：高F中位14→5、p90 16→9、max16→11；harms中位14→16、p90 15→17、max16→19；unmet p90.92→.54/max.92→.73；cares max25；safe min40（<nocare最坏51−11）。→g1仍是最温和的降高F尾部折中，但不是免费：最坏伤害+3、最坏safe探−11。
- **hard severe.8：高F尾部最干净、harms/cares尾部最重**：高F中位1/p90 3/max6；harms中位17/p90 19/max20；cares中位33/p90 38/max42；safe min31（<nocare最坏51−20）；unmet p90.21/max.34。→最深缓解、最大代价尾部。
- **soft g3：中位≈hard但高F尾部反而重于hard**：高F中位1≈hard1，但p90 4>hard3、max10>hard6（概率性求助让少数run留下更多高F）；同时harms p90 18<hard19、max19<hard20，cares max35<hard42，unmet p90.31>hard.21（不如hard，但<g1 .54），safe min37（>hard31但<g1 40）。→g3不是“更温和的hard”：尾部缓解不如hard、代价比hard轻、比g1重。
- **所有照看模式都降低safe探最坏与中位**：min nocare51→hard31/g140/g337；median74→52/63/56；即便g1保住最多安全探均值62.03，最坏run只有40<51；平均保住安全探≠每个run都保住。
- 40seed→100seed方向复现，且100seed里hard中位harms=17低于均值17.5、g3 max高F10更醒目——**均值会把不同风险偏好/最坏情形混在一起；风险口径不同结论不同**：怕高F尾部→hard（最干净）或g1（次之）；怕伤害/care尾部→g1或g3而非hard；g3中位近hard但尾部不如hard，不能只凭均值宣称g3≈hard。**没有统治性最优/没有免费照看**。
- 局限：手写阈值/概率/反馈/0–1标量、固定p_harm=.45、F=.70、40/100seed合成；无真实信任学习/关系/内稳态；**不是真实依恋/照看剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。测试3组全过。

## P2审计（14:03:32）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.11GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`460aab4`/`0af9254`/`0a3d19f`/`c1e08ee`/`581cb5a`/`cd83893`/`d4850bc`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_severe_soft_tail_validation.py
.\.venv\Scripts\python.exe tests\test_severe_soft_tail_validation.py   # 3组全过
```
