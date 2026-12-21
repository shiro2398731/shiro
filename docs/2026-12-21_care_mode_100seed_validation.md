# 阶段II·第171轮 S2-168：grounded care模式的100新seed复核——distress_first“缓解痛苦但绕过保护/伤近翻倍/新奇降”复现；tension_only_after_safety保安全/新奇但care很少用、几乎无缓解；不是成功（隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋/非语言表达证据。新增`tools/stage_ii_care_mode_validation.py`（输出`data/experiments/stage_ii_care_mode_validation.json`）与`tests/test_care_mode_validation.py`（3组全过）。100个新seed（1000–1099）×400步，p_harm=.45；全部配置total_crashes=0、lowE=0。

## 结果（100seeds均值）

| 工况 | novelty | harms | 高F步 | unmet | rests | soothes | cares | explores | safe_probes | avoids |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 默认, care=0 | 16.626 | 14.76 | .24 | .002 | 105.43 | .77 | 0 | 32.25 | 69.09 | 192.46 |
| F=.70, care=0 | 16.622 | **13.87** | **11.05** | **.649** | 102.31 | .64 | 0 | 30.04 | **74.02** | 192.99 |
| F=.70, care=.8 distress_first（旧） | **14.961** | **26.01** | **.7** | **.033** | **230.97** | 0 | **111.42** | **57.61** | **0** | **0** |
| F=.70, care=.8 tension_only_after_safety（新） | **16.616** | **13.87** | **11.05** | **.649** | 101.85 | 0 | **1.25** | 30.04 | **73.97** | 192.89 |
| 默认, care=.8 distress_first（旧） | **14.989** | **26.08** | .24 | 0 | **235.10** | 0 | **107.17** | **57.73** | **0** | **0** |
| 默认, care=.8 tension_only_after_safety（新） | **16.616** | **14.76** | .24 | .002 | 104.95 | 0 | **1.47** | 32.24 | 69.03 | 192.31 |
| T=.85, care=.8 tension_only_after_safety（新） | **16.556** | **14.94** | 0 | 0 | 103.91 | 0 | **5.90** | 32.65 | 67.64 | 189.90 |

## 解读（仅玩具）

- **distress_first负面强复现（100新seed）**：
  - 高恐惧F=.70+care=.8：高F步11.05→.7（−94%）、unmet.649→.033（−95%）——痛苦确实缓解；但**safe_probes74.02→0、avoids192.99→0**（保护动作全被求助替代）；explores30.04→57.61；**harms13.87→26.01（近翻倍）**；rests102.31→230.97；**novelty16.622→14.961（−10%）**；cares111.42。
  - 默认+care=.8：safe69.09→0、avoid192.46→0、explores32.25→57.73、harms14.76→26.08、rests105.43→235.10、novelty16.626→14.989（−9.8%），cares107.17，高F/unmet不变（.24/.002→.24/0）。
  - →简单“照看即降恐惧/谨慎/张力”会抹掉保护阈值并绕过安全探，伤更多、休息更多、新奇更少；只是安抚distress，不是安全基地成功。
- **tension_only_after_safety新模：避灾但几乎无帮助（100新seed复现）**：
  - F=.70+care=.8：nov16.616≈无照看16.622、harms13.87=无照看、高F11.05=无照看、unmet.649=无照看、rests101.85≈102.31、safe73.97≈74.02、avoid192.89≈192.99；cares仅1.25、soothes0——**安全保住了，恐惧缓解也没有了**。
  - 默认+care=.8：nov16.616≈默认16.626、harms14.76=默认、高F.24=默认、unmet.002=默认、safe69.03≈69.09；cares1.47、soothes0（替代了.77次自我安抚）——几乎中性。
  - T=.85+care=.8新模：高F0/unmet0、cares5.90（比默认care0的0多）、nov16.556略低于默认16.626（−.07）、harms14.94略高于14.76（+.18）、safe67.64≈69.09——仅轻微早期张力安抚/小取舍。
- 100seed与40seed方向一致，幅度略变；结论：**把求助放回安全之后**可避免旧模式保护丢失/伤害近翻倍/新奇下降，但简单care开关在恐惧高时轮不到、几乎无缓解；安全依恋/安全基地效应需要更丰富机制（信任/历史/照看者行为/安全替代等），不是一个care开关能解决。仍构造玩具/手选阈值反馈/固定care可得/无学习关系/无真实延迟语言；不是她本人证据，未接活P2/无LLM/不可部署或诊断。
- 测试3组：默认及F=.70旧模式负面方向、新模≈无照看（安全/新奇/伤害/高F/unmet容差）/默认近中性与T=.85轻微效果、全crash0/lowE0/复现；全过。

## P2审计（12:31:55）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.44GB、C盘free21.31GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_care_mode_validation.py
.\.venv\Scripts\python.exe tests\test_care_mode_validation.py   # 3组全过
```
