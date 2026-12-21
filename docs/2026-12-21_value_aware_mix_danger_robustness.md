# 阶段II·第149轮 S2-146：mixed safe回退在低危/高危下的稳健性——mix仍稳、比recover小增新奇/小伤害代价；全休息valueaware在两端都失败（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感证据。`integrated_safety_exploration_research.py`新增`value_aware_danger_robustness`；`tests/test_integrated_safety_exploration.py` 13组全过（新增危险稳健性测试）。40 seeds×400步，safe_novelty=.02（低价值safe），p_harm=.20/.70；全部策略/工况total_crashes=0。

## 结果（40seeds均值）

| p_harm | 策略 | 新奇总量 | 高恐惧步 | 平均伤害 | 未满足 | 低能步 | 冒险/安全探索 | 最终谨慎 |
|---:|---|---:|---:|---:|---:|---:|---|---:|
| .20 | integrated | 18.889 | 2.42 | 12.20 | .668 | .55 | 60.6/5.0 | 0 |
| .20 | recover .003 | 17.490 | .33 | 10.88 | .122 | .55 | 55.2/17.7 | .181 |
| .20 | valueaware(全休息) | 18.907 | .38 | 11.07 | **1.601** | .38 | 60.1/4.8 | .19 |
| .20 | **mix** | **17.667** | **.35** | **10.72** | **.142** | **.47** | 55.6/16.8 | .189 |
| .70 | integrated | 7.898 | 102.0 | 21.77 | 22.67 | .88 | 30.8/73.7 | 0 |
| .70 | recover .003 | 7.416 | 1.38 | 18.45 | .48 | .80 | 27.1/81.9 | .463 |
| .70 | valueaware(全休息) | 7.530 | 1.50 | **25.50** | **55.326** | .68 | 35.8/5.0 | .482 |
| .70 | **mix** | **7.507** | **1.48** | **19.10** | **.531** | .80 | 27.8/80.3 | .465 |

## 解读（仅玩具）

- **低危.20+低safe值**：recover新奇17.49、harms10.88、unmet.122、低能.55；**mix新奇17.667>recover、伤害10.72<recover、低能.47<recover、unmet.142稍高于.122但远低fixed.668**；高F.35<1（fixed2.42）。mix在低危/低safe时也小幅改善（+0.177新奇、-0.16伤害、-0.08低能；几乎无unmet代价）。
- **高危.70+低safe值**：recover高F1.38/harms18.45/unmet.48/nov7.416；**mix高F1.48/harms19.1/unmet.531/nov7.507**——相对recover仅小代价（高F+.10、伤害+.65、unmet+.051、新奇+.091），远好于fixed高F102/harms21.77/unmet22.67/nov7.898；mix还能保持强保护与低unmet。
- **全休息valueaware两端都失败**：
  - 低危.20：新奇18.907略超fixed18.889，但unmet1.601>fixed.668的2倍、>recover.122的13倍；harms11.07>recover10.88、safe4.8≪recover17.7。
  - 高危.70：新奇7.53≈fixed，unmet**55.326**（recover.48的100倍+）、harms**25.50>fixed21.77**>recover18.45、safe5≪81.9——高威胁下停走safe反而冒险更多/受伤更重、好奇积压更严重。全休息fallback不可取，两端都不稳。
- 结论：mix的“低价值safe仍定期/高好奇探索”在低危、中危(.45 S2-142/143)、高危都保持稳健：比recover小幅增新奇/伤害极小代价、避免unmet/保护崩坏；全休息valueaware在任何危险度都不可作为候选。测试13组（两端方向、valueaware高unmet/harm、无崩）全过。
- 局限：手选EMAα=.2/阈值.06/每3步/高好奇.85、40seeds（本danger稳健性尚未100seed）、0–1状态/独立伯努利风险/构造玩具/无真实延迟多威胁；非她本人内驱/主观体验/行为证据；未接活P2/无LLM/不可部署或诊断。

## P2审计（11:58:35）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.89GB、C盘free19.83GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_integrated_safety_exploration.py   # 13组全过
```
