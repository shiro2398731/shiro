# 阶段II·第29轮 S2-28：渐进脱敏/自适应冷却（玩具候选）【结果已更正】

> 玩具模型，不是活P2；无字/LLM。**更正说明**：初版实现把“剩余冷却步数cd”递减到0后再乘1.5/.7，导致自适应冷却受伤后长不起来、固定15只在开头休一次（初版p0 18步等数字作废）。已改成持久`base_cd`：每次暴露后更新base，再设`cd=base`用于下一次等待；以下均为修复后重跑结果。S2-27的rest_retry是“受伤才设冷却”，语义独立，不受此bug影响。

## 方法

`instinct_research.simulate_adaptive_cooldown(strategy, danger_prob=p, required_consecutive=3, initial_cooldown=10, cooldown_fixed=15, down=.7, up=1.5, min=1, max=60, max_trials=200, seed)`：
- 若cd>0→休息该步；cd=0→暴露：以p受伤→连续安全清零；否则安全→连续安全+1。连续3安全→cleared。
- `adaptive`：初始base_cd=10；每次暴露后：安全→base=round(max(1,base*.7))；受伤→base=round(min(60,max(1,base*1.5)))；然后cd=base。
- `fixed`：base恒15，每次暴露后cd=15（每次暴露间都休15步）。
- `force`：cd=0，不休息。
- p∈{0,.2,.5,.8}；200seeds×200试次；无字/LLM。

## 结果（修复后，200seeds mean）

| p | 策略 | 清除率 | 到清除试次 | 暴露数 | 受伤数 | 休息步 |
|---:|---|---:|---:|---:|---:|---:|
| 0 | force | 100% | 3 | 3 | 0 | 0 |
| 0 | fixed15 | 100% | 48 | 3 | 0 | 45 |
| 0 | **adaptive** | 100% | **25** | 3 | 0 | 22 |
| .2 | force | 100% | 5.0 | 5.0 | 1.06 | 0 |
| .2 | fixed15 | 97% | 75.0 | 4.91 | 1.05 | 73.8 |
| .2 | adaptive | 99.5% | 47.5 | 5.0 | 1.06 | 43.2 |
| .5 | force | 100% | 13.6 | 13.6 | 6.69 | 0 |
| .5 | fixed15 | 60.5% | 109.6 | 8.89 | 4.43 | 136.4 |
| .5 | adaptive | 57.5% | 80.7 | 8.32 | 4.14 | 123.1 |
| .8 | force | 72.0% | 80.1 | 113.7 | 91.1 | 0 |
| .8 | fixed15 | 6.5% | 108.3 | 11.66 | 9.16 | 182.4 |
| .8 | adaptive | 5.0% | 83.5 | 7.38 | **5.78** | 186.8 |

- **真安全p0**：adaptive冷却10→7→5…，25步清、比fixed15的48步快近一半；3次暴露0伤。
- p=.2：adaptive 47.5步清 vs固定75步，几乎都清（99.5% vs97%），伤1.06一样。
- p=.5：adaptive清57.5%/80.7步/伤4.14 vs fixed60.5%/109.6步/伤4.43——adaptive在清者里更快、伤略少，但清除率略低；两者都休息≥123步。
- p=.8：adaptive伤5.78/min→低于fixed9.16和force91.1；但清除率仅5%（fixed6.5%、force72%）。更多休息/更少暴露=更少伤，也更不容易学回安全。
- 结论：修复后自适应冷却确实会“安全时缩短、受伤时拉长”：安全环境更快敢信，危险环境少受伤；但危险中清除率低、休息多，是谨慎代价，不是免费。p=.5等中间危险下清得更快但暴露/伤不减太多；参数手选。

## 能说明/不能说明

**能说明**：自适应冷却（持久base_cd）在玩具中随安全/受伤史调整等待，安全环境比固定冷却恢复更快，高危环境受伤更少（代价清除率低）。

**不能说明**：
- 不是活P2证据；无真实疼痛/脱敏/主观体验；没有真实陪伴/安全信号/多线索。
- 参数手选；p固定；伤害仅计数；未接Stream/记忆/语言。
- 不能因高危时伤少就宣传更好：她同时也更少有机会发现世界变好（S2-29/30继续测）。

## 下一步

- S2-29危险→安全切换恢复、S2-30短安全窗口；文档见 `2026-12-20_stage_ii_cooldown_recovery.md`、`2026-12-20_stage_ii_safety_windows.md`。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 27组全过
.\.venv\Scripts\python.exe tools\stage_ii_adaptive_cooldown.py
```
结果JSON：`data/experiments/stage_ii_adaptive_cooldown_results.json`（不入git）。
