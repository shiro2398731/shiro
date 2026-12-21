# 阶段II·第113轮 S2-110：整合安全×疲劳三过门探索——100个全新seed（1000–1099）跨危险度复核（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。新增`tools/stage_ii_integrated_validation.py`（输出`data/experiments/stage_ii_integrated_validation.json`）与`tests/test_integrated_validation.py`（2组全过）。100个未用seed×400步，p_harm=.20/.45/.70；候选阈值与S2-109相同。CI为均值±1.96*sd/sqrt(n)。

## 结果（100seeds均值；crash为100seeds合计）

| p_harm | 策略 | 平均低能步 | 总崩溃 | 高恐惧步 | 平均伤害 | 新奇总量 | 未满足 |
|---:|---|---:|---:|---:|---:|---:|---:|
| .20 | always_risky | 1.46 | 17 | 6.6 | 12.2 | 19.52 | 1.6 |
| .20 | fatigue_only | **.54** | 0 | 5.6 | 12.1 | 19.47 | 1.4 |
| .20 | safety_only | 1.27 | 13 | 3.2 | 11.7 | 19.51 | .8 |
| .20 | **integrated** | .55 | **0** | **2.2** | **11.7** | 19.49 | **.6** |
| .45 | always_risky | 1.93 | 33 | 172.0 | 28.1 | 16.34 | 45.2 |
| .45 | fatigue_only | .77 | 0 | 169.0 | 27.9 | 16.29 | 44.5 |
| .45 | safety_only | 1.42 | 14 | 45.5 | 21.5 | 16.49 | 10.5 |
| .45 | **integrated** | **.71** | **0** | **45.1** | **21.4** | **16.50** | **10.3** |
| .70 | always_risky | 2.23 | 53 | 351.4 | 43.9 | 13.18 | 101.8 |
| .70 | fatigue_only | .93 | 0 | 342.6 | 43.2 | 13.21 | 99.2 |
| .70 | safety_only | 1.41 | 17 | 103.2 | 21.9 | 15.23 | 22.9 |
| .70 | **integrated** | **.81** | **0** | **101.5** | **21.9** | **15.23** | **22.4** |

- **三档危险度全部复现**：integrated崩0（always崩17/33/53，safety_only崩13/14/17；fatigue_only崩0但高恐惧/伤害/未满足与always接近）；integrated低能步.55/.71/.81，接近或低于最佳单门（p=.2 fatigue .54与integrated .55基本打平；p=.45/.70 integrated .71/.81低于fatigue .77/.93）；高恐惧步2.2/45.1/101.5，远低于fatigue的5.6/169/342.6，与safety_only 3.2/45.5/103.2相近或略低；平均伤害11.7/21.4/21.9≤fatigue 12.1/27.9/43.2，p=.45/.70与safety_only持平；未满足.6/10.3/22.4≤safety_only .8/10.5/22.9。
- 新奇：p=.2 integrated19.49 vs always19.52仅低.03；p=.45 16.50略高于always16.34；p=.70 15.23高于always13.18（因为高伤害减少、更多safe探索）；无新奇崩塌。
- CI/重复性测试通过（同seed可复现）；方向全部符合S2-109 40seed结果，说明非原seed偶然。
- **局限**：仍手选参数/0–1状态/独立伯努利风险/无学习/无社交/无长期漂移；整合门优势过好可能来自建模中直接提供safe替代且门阈值与模型匹配；低危p=.2 fatigue_only低能.54略优于integrated .55（并非所有指标integrated第一）；仅玩具，不是她本人内驱/主观体验/行为证据；未接活P2/无LLM/不可当部署值。

## P2审计（11:10:18）

- `ok=true`、critical/warnings=[]；WS0.16GB/OS可用20.57GB/磁盘20.79GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_integrated_validation.py
.\.venv\Scripts\python.exe tests\test_integrated_validation.py   # 2组全过
```
