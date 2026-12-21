# 阶段II·第250轮 S2-249：高gain×高可靠性组合尾救的100新seed正式复核——方向复现、幅度收窄：F=.90 g8+care1.0高F mean2.00/med2/p902/max2=hard care1.0，省cares6.89<7.44(−.55)/rests238.6<241.8(−3.2)（40seed为−.70/−4.5）；E=.15 g12+care1.0 mean2.00/med2/p902/max2=hard care1.0，省cares5.15<5.48(−.33)/rests243.2<245.4(−2.2)（40seed−.47/−3.5）；F=.70 g5+care1.0 0尾且比hard care1.0省cares4.57<5.48(−.91)/rests237.8<242.4(−4.6)，额外gain只白付cares+.39~.71/rests+1.3~3.2；g5 care.8在F=.70有高F.29/max2（非40seed max1）；缺旋钮仍留尾（g8 care.8/9 max7/6；g5 care1.0 F=.90 max8；E=.15 g8 care1.0 max5）——情境配对尾救在100seed成立、收益是省照看休息而非harms/nov

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。新增`tools/stage_ii_high_gain_reliability_validation.py`（输出`data/experiments/stage_ii_high_gain_reliability_validation.json`）与`tests/test_severe_high_gain_reliability_validation.py`（3组全过）；suite扩64文件。100个新seed（1000–1099）×400步，p_harm=.45，均postcare30+harm30；hard care.8/1.0 与g5/g8/g12/g20 × care .8/.9/1.0 × F=.90/F=.70/E=.15 F=.70；全crash0、lowE0。

## F=.90，k=30（100seeds均值；高F 均值/中位/p90/max）

| 配置 | harms | 高F 均值/中位/p90/max | unmet | nov | cares | safe | rests | explores |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| hard care.8 | 9.33 | 2.94/3/4/6 | .379 | 16.73 | 7.04 | 95.8 | 241.3 | 20.28 |
| **hard care1.0** | 9.51 | **2.00/2/2/2** | .240 | 16.74 | **7.44** | 95.2 | 241.8 | 20.60 |
| g5 care.8 | 9.35 | 4.15/3/8/8 | .408 | 16.73 | 6.02 | 95.7 | 235.6 | 20.34 |
| g5 care1.0 | 9.44 | 2.67/2/4/8 | .266 | 16.73 | 6.46 | 95.5 | 236.5 | 20.47 |
| g8 care.8 | 9.34 | 2.98/3/5/7 | .380 | 16.73 | 6.44 | 95.8 | 237.8 | 20.32 |
| g8 care.9 | 9.42 | 2.38/2/3/6 | .296 | 16.73 | 6.70 | 95.5 | 238.4 | 20.43 |
| **g8 care1.0** | **9.51** | **2.00/2/2/2** | **.240** | 16.74 | **6.89** | 95.3 | **238.6** | 20.59 |
| g12 care1.0 | 9.50 | 2.00/2/2/2 | .240 | 16.74 | 7.06 | 95.3 | 239.6 | 20.59 |
| g20 care1.0 | 9.50 | 2.00/2/2/2 | .240 | 16.74 | 7.21 | 95.3 | 240.6 | 20.59 |

## E=.15，F=.70，k=30（100seeds均值）

| 配置 | harms | 高F 均值/中位/p90/max | unmet | nov | cares | safe | rests | explores |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| hard care1.0 | 9.50 | **2.00/2/2/2** | .110 | 16.75 | **5.48** | 95.4 | 245.4 | 20.59 |
| g8 care.8 | 9.64 | 2.76/2/5/5 | .149 | 16.75 | 4.80 | 94.8 | 239.8 | 20.88 |
| g8 care1.0 | 9.59 | 2.44/2/3.2/5 | .131 | 16.75 | 5.04 | 94.9 | 240.9 | 20.79 |
| g12 care.8 | 9.56 | 2.44/2/3.2/5 | .131 | 16.76 | 4.98 | 95.1 | 241.7 | 20.74 |
| g12 care.9 | 9.52 | 2.21/2/3/5 | .120 | 16.75 | 5.09 | 95.3 | 242.7 | 20.63 |
| **g12 care1.0** | **9.52** | **2.00/2/2/2** | **.110** | 16.75 | **5.15** | 95.4 | **243.2** | 20.61 |
| g20 care1.0 | 9.52 | 2.00/2/2/2 | .110 | 16.75 | 5.28 | 95.3 | 244.0 | 20.61 |

（g5 care.8/.9/1.0在E=.15：高F均值3.32/3.19/3.08、med3、p905、max8/5/5、cares4.42/4.66/4.78、harms9.75/9.74/9.75；g5 care1.0仍max5。）

## F=.70，k=30（100seeds均值；高F 均值/max）

| 配置 | harms | 高F均值/max | unmet | nov | cares | rests | explores |
|---|---:|---|---:|---:|---:|---:|---:|
| hard care1.0 | 9.50 | 0/0 | 0 | 16.75 | 5.48 | 242.4 | 20.59 |
| g5 care.8 | 9.47 | .29/2 | .026 | 16.78 | 4.34 | 237.2 | 20.56 |
| g5 care.9 | 9.47 | .12/2 | .011 | 16.77 | 4.43 | 237.6 | 20.56 |
| **g5 care1.0** | **9.49** | **0/0** | 0 | 16.76 | **4.57** | **237.8** | 20.57 |
| g8 care1.0 | 9.51 | 0/0 | 0 | 16.75 | 4.96 | 239.1 | 20.60 |
| g12 care1.0 | 9.52 | 0/0 | 0 | 16.75 | 5.15 | 240.2 | 20.61 |
| g20 care1.0 | 9.52 | 0/0 | 0 | 16.75 | 5.28 | 241.0 | 20.61 |

## 解读（仅玩具；100seed确认方向、幅度收窄）

- **F=.90：g8+care1.0仍＝hard care1.0的清尾水平，且省cares/rests（幅度比40seed小）**：两者高F mean2.00/med2/p902/max2；g8+care1.0 cares6.89<hard7.44（−.55，40seed−.70）、rests238.6<241.8（−3.2，40seed−4.5）；harms9.51同、unmet.24同、nov16.74同、explores20.59≈20.60、safe95.3≈95.2。**两旋钮缺一不可**：g8 care.8/0.9仍max7/6（高F2.98/2.38）；g5 care1.0仍max8（mean2.67/p904）；g12/g20 care1.0同样清尾但cares7.06/7.21更多；g8 care1.0在gain≥8+care1.0中最省cares。
- **E=.15深疲劳：g12+care1.0仍＝hard care1.0清尾、省cares/rests收窄**：高F mean2.00/med2/p902/max2；cares5.15<hard5.48（−.33，40seed−.47）、rests243.2<245.4（−2.2，40seed−3.5）；harms9.52 vs hard9.50（+.02）、unmet.11同、nov16.75同、explores20.61≈20.59；g20 care1.0同尾但cares5.28更多；**g8 care1.0仍mean2.44/p903.2/max5**（深疲劳需要g12+care1.0）；g12 care.8/.9仍max5（mean2.44/2.21）。
- **F=.70：g5+care1.0仍是最省零尾档，且比hard care1.0省更多**：g5/g8/g12/g20 care1.0高F均0/max0、unmet0、harms9.49–9.52、nov16.75–16.76；cares4.57/4.96/5.15/5.28、rests237.8/239.1/240.2/241.0——**额外gain在F=.70只白付cares+.39~.71/rests+1.3~3.2**；g5 care1.0 cares4.57<hard care1.0 5.48（−.91）、rests237.8<242.4（−4.6）、harms9.49≈9.50、nov16.76≈16.75。g5 care.8高F.29/max2（fresh100不是40seed max1）、cares4.34/rests237.2，省.23 cares/.6 rests但留极残尾max2。
- **情境分档在100seed仍成立（幅度温和）**：F=.70→g5+care1.0；极端F=.90→g8+care1.0；深疲劳E=.15→g12+care1.0。收益=同hard care1.0清尾能力下更少照看/休息（省cares .33–.91、rests 2.2–4.6，换成百分比约4%–17%/1%–2%），**不改harms（≈9.5）或nov（≈16.75）**；是照看效率/残尾优化，不是伤害/新奇机制。缺可靠性或gain不足仍留尾；两个旋钮是互补的，不是万能药。40seed→100seed方向复现、残尾幅度略不同（g8 care.8 max7、F=.70 g5 care.8 max2），节省幅度收窄。100seed草稿、手写阈值/概率/反馈/0–1标量、固定p_harm=.45/postcare30+harm30、仅3情境；无真实信任学习/关系/内稳态；**不是真实依恋/看照剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。默认care0.8/gain默认/k默认0未变；测试3组全过。

## P2审计（15:29:27）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.20GB、C盘free18.30GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_high_gain_reliability_validation.py
.\.venv\Scripts\python.exe tests\test_severe_high_gain_reliability_validation.py   # 3组全过
```
