# 阶段II·第150轮 S2-147：mixed回退低/高危稳健性的100新seed复核——mix≈recover的小取舍（低危并非胜出）；全休息valueaware两端崩坏复现（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感证据。新增`tools/stage_ii_danger_robustness_validation.py`（输出`data/experiments/stage_ii_danger_robustness_validation.json`）与`tests/test_danger_robustness_validation.py`（2组全过）。100个新seed（1000–1099）×400步，safe_novelty=.02低值safe，p_harm=.20/.70；全部策略/工况total_crashes=0。

## 结果（100seeds均值）

| p_harm | 策略 | 新奇总量 | 高恐惧步 | 平均伤害 | 未满足 | 低能步 | 冒险/安全探索 | 最终谨慎 |
|---:|---|---:|---:|---:|---:|---:|---|---:|
| .20 | integrated | 19.035 | 2.16 | 11.69 | .554 | .55 | 60.81/4.50 | 0 |
| .20 | adaptive_recover .003 | 17.706 | .16 | 10.49 | .069 | .55 | 55.67/15.98 | .193 |
| .20 | valueaware(全休息) | 18.761 | .18 | 11.57 | **1.838** | .46 | 59.95/4.63 | .199 |
| .20 | **mix** | **17.744** | **.21** | **10.85** | **.089** | **.45** | 56.03/15.20 | .186 |
| .70 | integrated | 7.986 | 101.53 | 21.86 | 22.434 | .81 | 31.17/72.42 | 0 |
| .70 | adaptive_recover .003 | 7.253 | .93 | 18.60 | .338 | .72 | 26.62/82.82 | .464 |
| .70 | valueaware(全休息) | 7.755 | 1.07 | **25.41** | **53.262** | .56 | 36.39/5.00 | .477 |
| .70 | **mix** | **7.371** | **1.12** | **19.19** | **.406** | **.59** | 27.41/80.80 | .461 |

## 解读（仅玩具；修正40seed低危说法）

- **低危.20+低safe**：recover新奇17.706、伤害10.49、高F.16、unmet.069、低能.55、冒险55.67/安全15.98；mix新奇17.744（**仅+.038**）、低能.45（-.10）、勇敢56.03/安全15.20≈recover，但**伤害10.85>recover10.49（+.36）**、高F.21>.16（+.05）、unmet.089>.069（+.02）——40seed的“低危mix伤害更低(10.72<10.88)”在100seed**未复现**；mix在低危只是约等于recover、略有新奇/低能微利和伤 fears/unmet 小代价，仍远好于fixed（highF2.16、harms11.69、unmet.554）。不能称低危明显改善。
- **高危.70+低safe**：mix新奇7.371>recover7.253（+.118）、低能.59<.72（-.13）；但伤害19.19>recover18.60（+.59）、高F1.12>.93（+.19）、unmet.406>.338（+.068）。mix仍极强保护（高F远低fixed101.53、伤害<fixed21.86、unmet≪22.434），但40seed“mix≈recover且微好”更准确地说是**小取舍**：换到一点新奇/低能，付出一点伤害/恐惧/unmet，不是无代价改善。
- **全休息valueaware两端崩坏强复现**：
  - 低危.20：新奇18.761甚至<fixed19.035，unmet1.838>fixed.554的3.3倍、>recover.069的26.6倍；伤害11.57>recover10.49；安全探索4.63≪recover15.98。
  - 高危.70：新奇7.755<fixed7.986，伤害25.41>fixed21.86/recover18.60，unmet53.262≫一切，安全探索5.0≪82.82——停止safe探索导致高威胁下冒险增加、保护更差、好奇长期积压。
- 结论：mix在低/中/高危都**避免valueaware式崩坏、保持与recover近似**；它不是明显更优候选，而是“小新奇/低能收益换小伤害/fear/unmet代价”的稳健折中，低危微利、高危微损、中危（S2-143）小增新奇；是否值得取决于对伤害/新奇权重的真实价值判断。full-rest valueaware在两端都失败（100seed复现）。测试2组（低/高危方向、valueaware崩坏、同seed复现）全过。
- 局限：手选EMAα=.2/阈值.06/每3步/高好奇.85、0–1状态/独立伯努利风险/构造玩具/无真实延迟多威胁；100新seed只验证此模型；非她本人内驱/主观体验/行为证据；未接活P2/无LLM/不可部署或诊断。

## P2审计（11:59:15）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.95GB、C盘free19.83GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_danger_robustness_validation.py
.\.venv\Scripts\python.exe tests\test_danger_robustness_validation.py   # 2组全过
```
