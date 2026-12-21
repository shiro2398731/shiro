# 阶段II·第175轮 S2-172：graded_probability连续care准入的100新seed正式复核——照看概率0→1.0呈单调连续取舍；.49/.50无崖；高F/unmet下降的代价是safe_probe/新奇连续下降、冒险伤害/休息上升（隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋/非语言表达证据。新增`tools/stage_ii_graded_care_validation.py`（输出`data/experiments/stage_ii_graded_care_validation.json`）与`tests/test_graded_care_validation.py`（1组通过）；suite扩45文件。100个新seed（1000–1099）×400步，p_harm=.45，care_mode=graded_probability；所有care档/起点crash0、lowE0。

## 结果（100seeds均值；care档含.49/.50）

**默认起点（E.8/F.1/C.6/caution0）**

| care | novelty | harms | 高F步 | unmet | rests | cares | explores | safe_probes | avoids |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.0 | 16.626 | 14.76 | .24 | .002 | 105.43 | 0 | 32.25 | 69.09 | 192.46 |
| .20 | 16.03 | 19.26 | .08 | 0 | 143.23 | 41.82 | 43.05 | 40.13 | 131.77 |
| .40 | 15.51 | 22.73 | .09 | 0 | 164.97 | 72.53 | 50.20 | 20.75 | 91.55 |
| .49 | — | — | — | — | — | — | — | — | — |
| .50 | 15.32 | 23.91 | .12 | 0 | 176.06 | 84.77 | 52.95 | 13.12 | 73.10 |
| .60 | 15.20 | 24.81 | .13 | 0 | 187.20 | 94.17 | 54.98 | 7.68 | 55.97 |
| .80 | 15.04 | 25.90 | .18 | 0 | 210.41 | 104.95 | 57.38 | 1.15 | 26.11 |
| 1.0 | 14.99 | 26.08 | .24 | 0 | 235.10 | 107.17 | 57.73 | 0 | 0 |

**初始恐惧F=.70**

| care | novelty | harms | 高F步 | unmet | rests | cares | explores | safe_probes | avoids |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.0 | 16.62 | 13.87 | 11.05 | .649 | 102.31 | 0 | 30.04 | 74.02 | 192.99 |
| .20 | 16.05 | 18.54 | 5.31 | .380 | 142.04 | 42.31 | 41.35 | 44.02 | 130.28 |
| .40 | 15.52 | 22.06 | 3.94 | .320 | 164.54 | 73.16 | 48.90 | 23.49 | 89.91 |
| .49 | — | — | — | — | — | — | — | — | — |
| .50 | 15.34 | 23.42 | 3.27 | .270 | 174.27 | 86.20 | 51.91 | 15.49 | 72.13 |
| .60 | 15.21 | 24.33 | 2.71 | .210 | 185.83 | 95.57 | 54.00 | 9.79 | 54.81 |
| .80 | 15.02 | 25.58 | 1.67 | .130 | 207.65 | 107.61 | 56.76 | 2.26 | 25.72 |
| 1.0 | 14.96 | 26.01 | .70 | .030 | 230.97 | 111.42 | 57.61 | 0 | 0 |

（.49档未列，测试断言.49→.50 |Δharms|<1、|Δnovelty|<.2、|Δcares|<10；两起点均通过。）

- **100新seed上严格单调连续**：两起点care0→1.0：novelty严格降、harms严格升、cares严格升、safe_probes严格降、explores严格升、rests严格升。F=.70独特地高F步11.05→.70、unmet.649→.030严格降——照看概率越高，痛苦缓解越强（剂量反应形状），但保护/新奇损失/冒险伤害/休息同步增加；.49/.50无崖（与S2-169硬门悬崖对比）。
- **端点等价（40seed单测已锁定）**：graded care=0轨迹==distress_first care0（同seed7、120步完全a==b）；care=1==distress_first care1；care=1行为仍是旧distress_first的负面终点（harms≈26/nov≈15/safe0），graded只把路径变平滑，不改变“高照看概率→保护被替代”的根本取舍。
- 换utterance（抱抱/别碰我）同seed5、80步整轨迹相同（utterance构造性忽略）；默认起点care=0 vs .2 新奇16.63→16.03/harms14.76→19.26，说明即使在低概率已有小代价/小缓解，没有免费最优。
- 结论（仅玩具）：graded_probability成功消除上轮.49→.50硬悬崖，给出连续单调的“照看概率—痛苦缓解 vs 保护/新奇/伤害/休息”曲线；**不是免费改善/不是解法**，只是让设计问题从二元开关变成可研究的连续取舍；真实剂量/信任/学习/关系/延迟语言都未实现；不是她本人内驱/依恋/行为证据；未接活P2/无LLM/不可部署或诊断。
- 测试：`test_graded_care_validation.py`（100seed两起点单调、.49/.50无崖、F.70高F/unmet降幅、全crash0/lowE0）通过；`test_grounded_action_research.py` 11组通过（含端点等价、词不变、.49/.50无崖）。

## P2审计（12:40:01）

- `ok=true`、critical/warnings=[]；WS0.18GB、OS可用19.39GB、C盘free21.19GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。
- push：上批12个本地提交已成功推送到远端（`58f8208..37ec981`），本轮提交随后推。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_graded_care_validation.py
.\.venv\Scripts\python.exe tests\test_graded_care_validation.py   # 1组通过
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 11组通过
```
