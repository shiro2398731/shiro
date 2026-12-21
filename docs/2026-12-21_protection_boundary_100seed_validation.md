# 阶段II·第220轮 S2-219：照看后保护窗k30边界的100新seed正式复核——danger×fear×energy全网格22个模型单元关系全部成立（BAD=0）：k30 harms<nocare且<k0、高F≤k0、novelty>nocare−.35、safe探>k0；但每单元rests>nocare/k0且explores<nocare/k0；稳健正面折中仍非免费（不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。新增`tools/stage_ii_protection_boundary_validation.py`（输出`data/experiments/stage_ii_protection_boundary_validation.json`）与`tests/test_severe_protection_boundary_validation.py`（3组全过）；suite扩56文件。100个新seed（1000–1099）×400步，`post_care_protect_steps` k=0/30，hard severe.8/soft g3 vs nocare；三组网格：danger .20/.45/.70（F=.70）、initial_fear .10/.30/.50/.70/.90（p_harm=.45）、energy .15/.50/.80（p_harm=.45，F=.70）→11单元×2模式=22模型单元；全crash0、lowE0。

## 全网格关系校验（每单元）

`BAD: 0`：对每个k30模式，以下全部满足：
- harms < nocare且< k0；
- 高F步 ≤ k0（+0.02容差）；
- novelty > nocare − .35；
- rests > nocare且> k0；
- explores < nocare且< k0；
- safe probes > k0。

→40seed草稿（S2-217）的保护窗k30边界方向在100个新seed全网格复现，没有反例单元。

## 锚点（100fresh均值）

**低危 p_harm=.20，F=.70**

| 策略 | harms | 高F步 | novelty | rests | explores | safe_probes | cares |
|---|---:|---:|---:|---:|---:|---:|---:|
| nocare | 10.15 | 8.63 | 18.87 | 239.17 | 49.72 | 29.11 | 0 |
| hard k0 | 11.50 | .61 | 18.91 | 268.53 | 55.69 | 14.35 | 10.92 |
| **hard k30** | **9.13** | **.29** | 18.62 | 278.74 | 44.62 | 40.22 | 5.17 |
| **g3 k30** | **9.31** | **.92** | 18.67 | 271.22 | 45.55 | 38.21 | 4.31 |

**高危 p_harm=.70，F=.70**

| 策略 | harms | 高F步 | novelty | rests | explores | safe_probes | cares |
|---|---:|---:|---:|---:|---:|---:|---:|
| nocare | 15.36 | 13.42 | 15.69 | 46.82 | 21.79 | 92.80 | 0 |
| hard k0 | 20.55 | 2.06 | 14.76 | 81.52 | 29.48 | 71.24 | 42.11 |
| **hard k30** | **11.63** | **.29** | **15.83** | 193.61 | 16.30 | 103.78 | 18.25 |
| **g3 k30** | **11.88** | **.96** | **15.84** | 170.65 | 16.65 | 103.21 | 16.48 |

**初始恐惧F=.10（无初始高F）**：nocare harms14.76/高F.24/unmet0/nov16.63/rests105.43/explores32.25/safe69.09；hard k0 harms18.15/高F.24/nov16.20/rests147.32/explores40.44/safe47.27/cares31.31；hard k30 harms11.86/高F.24/nov16.55/rests220.27/explores25.83/safe82.34/cares14.12。→即使没有高F可降，k30仍把harms压到<14.76，nov≈nocare，高F不变；代价仍是rests+114.8、explores−6.4。

**E=.80（中危F=.70标准）**：nocare harms13.87/高F11.05/nov16.62/rests105.7?（100fresh此处为102.31）/explores30.04/safe74.02；hard k30 harms11.06/高F.29/nov16.57/rests222.08/explores23.78/safe?（>k0）/cares13.78；g3 k30 harms11.24/高F.94/nov16.57/rests203.02/explores24.3/cares12.3。

（中间危险、初始恐惧 .30/.50/.70/.90、能量 .15/.50 的逐项值见`tools/stage_ii_protection_boundary_validation.py`输出JSON；关系全部通过。）

## 解读（仅玩具）

- **稳健性100seed复现**：保护窗k30在危险 .20–.70、初始恐惧 .10–.90、能量 .15–.80全网格22个单元内均同时压低harms（<nocare且<k0）、压低/不增high-fear步（vs k0）、novelty接近nocare（>nocare−.35，锚点中低危−.25、高危+.14），safe探>k0；crash0/lowE0。
- **代价恒定存在**：每个单元k30都rests>nocare且>k0、explores<nocare且<k0——更多休息/保护探、更少危险探索；低危时k30 harms只比nocare低约.84–1.02（幅度小）、novelty低约.20–.25、rests升约32–40、explores降约4–5；高危时harms从nocare15.36→11.63/11.88、高F13.42→.29/.96、novelty反超（15.83/15.84>15.69），但rests46.8→193.6/170.7、explores21.8→16.3/16.7。→**越危险，保护窗相对nocare的收益越大、新奇反而更好；越安全，收益较小、新奇/活动代价占比更明显**；一致的是它把节奏变保守，不是免费午餐。
- **F=.10无高F可降仍有效**：靠更多rests/safe探减少伤害，novelty≈nocare；说明保护窗不只作用于“高恐惧”，还通过时间窗改动作节奏压低环境风险。**E=.15深疲劳**关系通过：高F仍残余（40seed2.30/3.17；100seed关系全通过），不能替代照看降fear；Energy .15的k30代价高（rests↑）。
- 结论（仅玩具）：保护窗k30是**跨环境稳健、但恒定以更多休息/更少危险探索为代价的正面折中**；k30只是网格代表，k≤6无用、10–60越长越安全越少冒险；没有证明它是唯一/最优k，未接活、无100seed per-seed尾部、无真实关系/信任学习/内稳态。手写阈值/概率/反馈/0–1标量、固定p_harm；**不是真实依恋/看护剂量现实结论或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。默认k=0未变。测试3组全过。

## P2审计（14:16:19）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用16.94GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_protection_boundary_validation.py
.\.venv\Scripts\python.exe tests\test_severe_protection_boundary_validation.py   # 3组全过
```
