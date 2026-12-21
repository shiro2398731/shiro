# 阶段II·第206轮 S2-204：severe/soft张力门槛的100新seed正式复核——纯高张力时含gate与fear-only近似等效（T最终.009~.012 vs无照看.348）、不劫持soothe；中等恐惧+高张力时gate改善缓解且成本近同；高恐惧时hard gate=fear-only逐项相同、soft g3 gate仍改善；仍非免费、仅玩具

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。新增`tools/stage_ii_severe_tension_gate_validation.py`（输出`data/experiments/stage_ii_severe_tension_gate_validation.json`）与`tests/test_severe_tension_gate_validation.py`（3组全过）；suite扩54文件。100个新seed（1000–1099）×400步，p_harm=.45，初始T=.90，初始F=.10/.40/.70，care=.8；对照nocare/hard gate(.85)/hard fear-only(T阈值2.0)/soft g3 gate/soft g3 fear-only；全部crash0、lowE0。utterance仍故意忽略（构造性）。

## 结果（100seeds均值）

**T=.90，F=.10（纯高张力、低恐惧）**

| 策略 | novelty | harms | 高F步 | unmet | rests | cares | safe_probes | 最终T |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nocare | 16.603 | 14.73 | .00 | 0 | 104.52 | 0 | 68.93 | .348 |
| hard gate.85 | 16.167 | 18.16 | .18 | .002 | 147.73 | 32.30 | 46.81 | .009 |
| hard fear-only(Tgate2) | 16.176 | 18.11 | .00 | 0 | 146.79 | 31.29 | 47.18 | .012 |
| soft g3 gate.85 | 16.252 | 17.46 | .18 | .002 | 138.20 | 26.19 | 51.28 | .011 |
| soft g3 fear-only | 16.262 | 17.35 | .00 | 0 | 138.02 | 25.35 | 51.65 | .009 |

**T=.90，F=.40（中等恐惧+高张力）**

| 策略 | novelty | harms | 高F步 | unmet | rests | cares | safe_probes | 最终T |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nocare | 16.592 | 14.37 | 5.14 | .257 | 101.08 | 0 | 71.01 | .348 |
| hard gate.85 | 16.179 | 17.94 | **.54** | **.020** | 147.33 | 32.63 | 47.53 | .008 |
| hard fear-only | 16.192 | 17.92 | 1.30 | .083 | 147.10 | 32.39 | 47.58 | .005 |
| soft g3 gate.85 | 16.253 | 17.34 | **.56** | **.020** | 136.95 | 26.61 | 52.17 | .023 |
| soft g3 fear-only | 16.276 | 17.35 | 1.32 | .084 | 137.23 | 26.42 | 52.11 | .019 |

**T=.90，F=.70（高恐惧+高张力）**

| 策略 | novelty | harms | 高F步 | unmet | rests | cares | safe_probes | 最终T |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nocare | 16.612 | 13.83 | 11.35 | .610 | 100.62 | 0 | 74.04 | .363 |
| hard gate.85 | 16.208 | 17.47 | **.98** | **.095** | 146.88 | 32.24 | 50.61 | .010 |
| hard fear-only | 16.208 | 17.47 | **.98** | **.095** | 146.88 | 32.24 | 50.61 | .010 |
| soft g3 gate.85 | 16.286 | 16.70 | **.99** | **.096** | 136.29 | 25.92 | 55.49 | .011 |
| soft g3 fear-only | 16.289 | 16.70 | 1.62 | .143 | 136.29 | 25.88 | 55.51 | .012 |

## 解读（仅玩具）

- **纯高张力F=.10：含张力门槛与fear-only近似等效，且不劫持soothe**（100seed复现40seed）：hard gate vs fear-only高F.18 vs0（两者绝对值都很小）、cares32.30 vs31.29（差1.01）、harms18.16 vs18.11、最终T.009 vs.012；soft g3 .18 vs0、cares26.19 vs25.35（差.84）、harms17.46 vs17.35、最终T.011 vs.009。所有照看模式最终T .009–.023（nocare .348）——张力被解决；机制检查（seed0）：`seek_care → soothe`后T=.75<.85，soothe接管不再反复求助。→无明显劫持/误伤；但纯高张力仍有照看成本（hard harms18.16 vs nocare14.73），只是换来张力快速降低。
- **中等恐惧+高张力F=.40：含gate改善缓解，成本近同**：hard gate高F.54<fear-only1.30（−.76）、unmet.020<.083（−.063）、cares32.63≈32.39、harms17.94≈17.92；soft g3 gate高F.56<1.32、unmet.020<.084、cares26.61≈26.42、harms17.34≈17.35。→gate更早接住“紧张+中等恐惧”组合。
- **高恐惧+高张力F=.70**：hard gate与fear-only逐项完全相同（.98/.095/17.47/32.24）——初始高恐惧已触发，张力门槛不再额外改变动作序列；soft g3 gate高F.99<fear-only1.62（−.63）、unmet.096<.143（−.047）、cares25.92≈25.88、harms16.70=16.70——soft gate继续改善缓解且成本近同。
- 结论（仅玩具）：100新seed复现40seed——severe/soft的`fc≥.60或T≥.85`张力门槛在此边界对组合信号合理：纯高张力时不反复讨安慰/不挤掉soothe，中/高恐惧组合时提高缓解且不增成本；**不是免费最优/非解法**：纯高张力低恐惧仍付照看成本（harms+~3.4 over nocare），只是换来张力近零；全部手写阈值/概率/反馈/0–1标量/固定p_harm、无真实信任学习关系照看者差异延迟语言；**不是真实依恋/照看剂量现实结论或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。测试3组全过。

## P2审计（13:41:16）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.58GB、C盘free18.76GB（修复测试临时泄漏后稳定）、index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_severe_tension_gate_validation.py
.\.venv\Scripts\python.exe tests\test_severe_tension_gate_validation.py   # 3组全过
```
