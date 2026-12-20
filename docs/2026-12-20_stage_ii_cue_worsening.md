# 阶段II·第45轮 S2-44：线索缓慢变坏——信任会降，但固定试探还会一直挨伤（玩具候选）

> 玩具模型，不是活P2；无字/LLM。S2-43测线索缓慢变好；本轮反方向：前250步线索 truthful（噪声.1）+随机安全窗/危险块，让她信任较高；之后300步线索正确率从.9线性降到0（最终完全反着亮：危险时显示安全、安全时显示危险），之后保持0，总1000试次。full horizon不因clear停；比较trust+低频试探(interval20) vs 几乎不试探(interval=10^9，仅初始一次试探机会)。随机窗均值10/20/40/80，40seeds；无字/LLM；仍玩具候选，不接活P2。

## 方法

`instinct_research.simulate_cue_worsening_full_horizon(mean_safe_window, probe_interval, good_until=250, worsen_span=300, cue_noise_good=.1, total_trials=1000, trust_threshold=.5, trust_loss_mult=.5, trust_gain=.25, ...)`：
- 试次≤250：观察线索以rel=.9等于phase_safe（噪声.1）；251–550：rel从.9线性降到0；>550：rel=0（完全反着亮）。
- 信任/试探/冷却同S2-42：高线索且trust≥.5→立即行动；trust<.5时每interval允许一次试探；安全→trust+.25、base×.7；受伤→trust×.5、base×1.5 max45；连续3安全clear（但全程继续，记录clear次数/首次clear）。
- 统计good段(≤250)/worsening段(251–550)/bad段(>550)受伤、false-safe伤（高线索却受伤）、总伤、终trust、probes。

## 结果（40seeds mean；四窗均值10/20/40/80）

| 安全窗均值 | 模式 | 清除次数 | good伤 | worsen伤 | bad伤 | 总伤 | false-safe伤 | 终trust | 试探次数 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | probe20 | 2.0 | 8.2 | 11.3 | 16.4 | 35.9 | 35.9 | .09 | 41.5 |
| 10 | no-probe | .05 | 3.05 | **0** | **0** | **3.05** | 3.05 | .16 | 1 |
| 20 | probe20 | 5.6 | 9.0 | 11.1 | 14.6 | 34.6 | 34.6 | .08 | 39.1 |
| 20 | no-probe | .05 | 3.05 | 0 | 0 | 3.05 | 3.05 | .16 | 1 |
| 40 | probe20 | 19.8 | 8.2 | 11.5 | 11.4 | 31.1 | 31.1 | .10 | 32.8 |
| 40 | no-probe | .05 | 3.05 | 0 | 0 | 3.05 | 3.05 | .16 | 1 |
| 80 | probe20 | 35.0 | 7.4 | 8.6 | 9.0 | 25.0 | 25.0 | .09 | 25.8 |
| 80 | no-probe | .05 | 3.05 | 0 | 0 | 3.05 | 3.05 | .16 | 1 |

- **信任确实下降了**：最终trust probe20≈.08–.10、no-probe≈.16，都低于阈值.5（远低于初始1.0）；good段也因噪声.1出现若干false-safe伤（3–9）把trust往下拉。但**信任下降没有阻止固定间隔的试探**。
- **在持续变坏的线索上，低频试探是持续挨伤**：probe20在good/worsening/bad三段都受伤（合计25–36）；no-probe几乎只在good段受伤3.05，worsening/bad都是0伤、总伤3.05。probe20的试探确实让某些安全窗口里恢复信任并多clear（mean80 35次clear，mean10 2次），但在最终坏透的世界里bad段仍受9–16.4伤——为偶尔的真安全，持续付假安全的代价。
- 所以S2-42“低频试探解锁死”的好处在**线索会恢复**时成立；线索长期/持续变坏时，同一机制会害她：**一直没有停止试探，就没有停止受伤**。需要让试探间隔随连续失败变长/在确认长期坏线索后收手，或成本/上限；不能靠固定间隔“永远留门”。
- no-probe虽伤少（3.05）但几乎不再clear（clearances .05）、信任.16——它是“保护自己但放弃恢复”的另一端；不是更好，只是不同代价。

## 能说明/不能说明

**能说明**：在候选里，线索缓慢变坏时trust会下降（终.08–.16<.5），但固定interval20试探还会在坏透阶段继续造成9–16.4伤（总25–36），显著高于几乎不试探的3.05；有恢复收益（clear次数）也有持续风险，显示试探策略需随世界持续变坏而收手。

**不能说明**：
- 不是活P2证据；无真实信任/欺骗/主观；不证明她会“被伤多久才醒”或真实亲密关系。
- 线索正确率线性下降到0、good_until250/worsen300、trust参数/interval/随机窗/40seeds手选；full horizon把clear后仍暴露也计入；没有多线索/人/恢复可能；未接Stream/记忆/语言。
- no-probe也并非理想：几乎不再恢复；不应用“伤少”说它更优。

## 下一步候选

- S2-45：让**试探间隔随连续失败增长/可停**（例如连续试探受伤→interval翻倍；长期坏线索就收手但保留极低频率），看能否在缓慢变坏时少伤、在变好后仍能恢复；或把候选接临时Stream影子。仍隔离、不接活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 41组全过
.\.venv\Scripts\python.exe tools\stage_ii_cue_worsening.py
```
结果JSON：`data/experiments/stage_ii_cue_worsening_results.json`（不入git）。
