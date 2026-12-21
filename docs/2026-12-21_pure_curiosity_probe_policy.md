# 阶段II·第157轮 S2-154：纯好奇触发的safe复测（无定时器）——阈值.4≈period3新奇但伤害/unmet/低能更低；高阈值不爆unmet但要更多伤害（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感证据。`integrated_safety_exploration_research.py`新增`adaptive_gate_value_aware_need`策略与`pure_curiosity_probe_sweep`；`tests/test_integrated_safety_exploration.py` 16组全过（新增纯好奇触发测试）。40 seeds×400步，p_harm=.45，safe_novelty=.02低值safe；全部策略/工况total_crashes=0。

## 机制

- `adaptive_gate_value_aware_need`：与mix相同的safe价值EMA（初始.12；每次safe后EMA=.8*EMA+.2*safe_novelty）、caution按recover(.003)在safe/rest衰减、受伤+.15/无伤冒险−.02；**没有周期定时器**：
  - 若safe价值EMA≥阈值.06→safe；
  - 若EMA<.06（低价值safe）：当谨慎拦下冒险且可探索时，**仅当curiosity > 阈值（扫描.40~.75）才做safe，否则rest**。
- 目的：去掉“每3步”的任意计时器，让低价值safe是否复测由好奇需求本身决定；理论上也能随好奇积压自动防止unmet爆炸。

## 结果（40seeds均值；curiosity阈值扫描，无timer）

| 策略/阈值 | 新奇总量 | 高恐惧步 | 平均伤害 | 未满足 | 低能步 | 冒险/安全探索 |
|---|---:|---:|---:|---:|---:|---|
| recover .003 | 10.698 | .72 | 16.32 | .26 | .75 | 36.5/60.3 |
| mix period3/ct.85 | 11.344 | .65 | 16.88 | .263 | .70 | 38.9/54.8 |
| **pure ct=.40** | **11.350** | **.68** | **16.75** | **.250** | **.65** | **38.9/54.7** |
| pure ct=.45 | 11.515 | .78 | 17.50 | .282 | .65 | 40.0/51.6 |
| pure ct=.50 | 11.269 | .72 | 18.23 | .269 | .55 | 39.6/52.3 |
| pure ct=.55 | 11.771 | .75 | 18.60 | .270 | .55 | 41.5/47.4 |
| pure ct=.60 | 11.513 | .90 | 18.90 | .326 | .55 | 40.9/48.9 |
| pure ct=.65 | 11.787 | .95 | 19.32 | .326 | .55 | 42.1/45.4 |
| pure ct=.70 | 11.722 | .95 | 19.68 | .322 | .55 | 42.1/45.7 |
| pure ct=.75 | **12.391** | .93 | **19.55** | **.373** | .55 | 44.3/39.8 |

## 解读（仅玩具）

- **纯好奇触发ct=.40**：新奇11.350≈mix period3 11.344、>recover10.698（+.652）；伤害16.75<mix16.88且≈recover16.32（+.43）；高F.68<recover.72<mix.65? 略高于mix.65、但<1≪fixed；unmet.250<recover.26<mix.263；低能.65<recover.75< mix.70；冒险38.9≈mix；安全54.7≈mix。→去掉定时器、只靠好奇阈值.4触发，就能拿到与period3相当的新奇，同时更少伤害/unmet/低能（高F仅比mix.65略高.03）；对recover仍有新奇增益+.652、伤害+.43、lowE−.10，unmet/lowE甚至优于recover。是一个更简洁、更少任意性的候选。
- **阈值越高（更少需求触发safe）→新奇更高、伤害更高**：ct.4→.75新奇11.35→12.391、伤害16.75→19.55、安全探索54.7→39.8、冒险38.9→44.3；**unmet始终<.4**（ct.75=.373），不像长周期timer+高阈值（period8/ct.9=.90时unmet5.32爆炸）：纯好奇触发时，只要好奇>阈值就会去safe，所以不会让它无限积压到阈值以上太久——这是需求闸的本质优势（但代价是更多伤害/更少安全探索）。
- 中等阈值序列非单调（ct.45＞ct.50新奇、ct.55后等），随机/路径依赖存在；整体趋势是阈值升→新奇/伤害升、safe探索降；ct.4是偏保护的保守选择，ct.75偏新奇；无唯一最优。
- 测试16组：ct.4≈mix/优于recover（新奇/伤害/unmet/lowE方向）、ct.75新奇更高/伤害高/safe少但unmet<.5、全阈值unmet<.5/高F<1/无崩、复现；全过。
- 局限：手选阈值扫描/40seeds（尚未100seed留出）、仅safe.02低值/p_harm=.45、0–1状态/独立伯努利风险/构造玩具、无真实延迟多威胁；纯好奇触发仅是本玩具里更简洁的候选，不是真实内驱/行为证据；未接活P2/无LLM/不可部署或诊断。

## P2审计（12:07:46）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.85GB、C盘free19.64GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_integrated_safety_exploration.py   # 16组全过
```
