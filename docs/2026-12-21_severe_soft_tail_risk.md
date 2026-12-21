# 阶段II·第214轮 S2-212：severe/soft照看的每seed尾部风险（40seed，F=.70，p_harm=.45）——均值看不到的取舍：g1砍高F尾部（p90 16→7/max16→9）但harms尾部+2~3（p90 15→17/max15→18）；hard高F尾部最好（p90 2/max5）却harms/cares尾部最重（p90 19.1/max20，cares max43）；g3中位高F好（median1≈hard）但高F尾部反而重于hard（p90 5/max7），同时harms/cares尾部较轻；所有照看都降低safe探最坏底；仍玩具

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。`grounded_action_research.py`新增`_quantile_sorted`与`severe_soft_tail_risk`；`tests/test_grounded_action_research.py` **25组全过**（新增尾部风险测试）。40 seeds×400步，p_harm=.45，F=.70，nocare/hard severe.8/soft g1/soft g3；每seed统计harms、high_fear_steps、unmet_integral、novelty、cares、safe_probes的median/p90/min/max/mean；全crash0、lowE0（前轮已验证均值）。尾部p90用线性插值。

## 每seed分布（40seeds）

| 策略 | harms 中位/p90/最大 | 高F步 中位/p90/最大 | unmet 中位/p90/最大 | cares 中位/p90/最大 | safe_probes 最小/中位/p90 |
|---|---|---|---|---|---|
| nocare | 14 / 15 / 15 | 7 / 16 / 16 | .39 / .92 / .92 | 0 / 0 / 0 | 54 / 72.5 / 87.1 |
| hard severe.8 | 18 / 19.1 / 20 | **1 / 2 / 5** | .03 / .14 / .37 | 31.5 / 40 / 43 | 32 / 49 / 65 |
| **soft g1** | 16 / 17 / 18 | 4 / 7 / 9 | .31 / .42 / .53 | 16.5 / 21 / 22 | **47** / 61.5 / 77.2 |
| **soft g3** | 17 / 18.1 / 19 | 1 / 5 / 7 | .10 / .35 / .40 | 27.5 / 33.1 / 37 | 37 / 54.5 / 69 |

（novelty：nocare中位16.68/p90 17.29/min15.74；hard中位16.22/p90 16.91/min15.0；g1中位16.41/p90 17.13/min15.33；g3中位16.26/p90 16.98/min15.21。均值harms：13.82/17.60/15.78/16.93；均值高F：10.10/.95/4.12/1.62。）

## 解读（仅玩具）

- **均值隐藏尾部**：均值显示g1高F4.12、g3 1.62、hard .95，但每seed的**最坏情形**并不按均值排序：
  - **g1**：高F中位7→4、p90 16→7、max16→9——大幅砍掉高F尾部；代价是harms中位14→16、p90 15→17、max15→18（+2~3最坏伤害），且仍有9步高F的最坏run（不是hard那样清零）。unmet p90 .92→.42、max.92→.53，cares max22，safe探min47（比nocare min54低7）。
  - **hard severe.8**：高F尾部最干净（median1/p90 2/max5，历史最高也仅5步）；但harms中位18/p90 19.1/max20（比nocare最坏+5），cares中位31.5/p90 40/max43，safe探min32（比nocare最坏低22）——**最深缓解、最重尾部代价**。
  - **soft g3**：中位高F1≈hard，但**高F尾部重于hard**（p90 5 vs2、max7 vs5）：概率性求助让少数run留下更多高F；同时harms中位17/p90 18.1/max19<hard、cares max37<43、unmet p90.35<硬.14? 实际.35>.14（不如hard），safe min37<47g1但>32hard。→g3不是“更温和的hard”，在尾部缓解上不如hard、代价上比hard轻、比g1重。
  - **所有照看模式都降低safe探最坏底**：nocare min54/中位72.5；hard32/49；g137?47/61.5；g337/54.5——即使g1保住了最多安全探均值62.3，最坏run仍只有47（<nocare最坏54），说明“平均保住安全探”不保证每个run。
- 结论（仅玩具）：**g1是“砍高F尾部且代价最温和”的折中；hard是“高F尾部最优但有最大harms/cares尾部”；g3中位接近hard但高F尾部输给hard，不能只凭均值宣称g3≈hard**。风险口径不同结论不同：如果怕高F尾部选hard/g1看p90、如果怕伤害尾部选g1/g3而非hard；**没有统治性最优、没有免费照看**——仍需按风险偏好/处境选。40seed草稿、手写阈值概率反馈/0–1标量、固定p_harm；无真实信任学习/关系/内稳态；**不是真实依恋/照看剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。25组grounded测试全过。

## P2审计（13:59:48）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.16GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`460aab4`/`0af9254`/`0a3d19f`/`c1e08ee`/`581cb5a`/`cd83893`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 25组全过
```
