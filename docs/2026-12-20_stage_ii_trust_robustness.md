# 阶段II·第50轮 S2-49：信任/试探/退避候选的稳健性网格（玩具候选；不接活P2）

> 玩具模型，不是活P2；无字/LLM。S2-45的max80/trust(.25,.5)是手选；本轮扫**信任增益{.15,.25,.35} × 受伤损失系数{.35,.5,.65} × 退避上限{40,80,160}**（27格），在heal与worsen×安全窗均值20/80下，每格20seeds，共2160条episode；看方向是否稳定/是否只是挑参数好看。仍不接活P2。

## 方法

`instinct_research.simulate_adaptive_probe_trust(mode='heal'|'worsen', mean_safe_window=20/80, initial_interval=20, max_interval=40/80/160, backoff=2, trust_gain=g, trust_loss_mult=l, seed)`：
- heal：前300步线索假高+环境p=1，之后噪声.1+随机安全窗，首次clear停；worsen：好250步→300步正确率.9→0→坏到1000步，不停。
- 指标：heal清除率/到清试次/总伤；worsen总伤/clearances/终trust。每格合并mean20+mean80共40条。
- 注意：`heal`总步数1500，20seeds×2窗=40条；worsen同40条。无字/LLM。

## 代表性结果（完整27行在JSON）

| trust_gain | loss_mult | cap | heal清率/到清/总伤 | worsen总伤/clearances/终trust |
|---:|---:|---:|---|---|
| .15 | .5 | 40 | 93% / 600 / 14.5 | 18.9 / 12.9 / .05 |
| .15 | .5 | 80 | 90% / 675 / 10.1 | 13.4 / 7.9 / .05 |
| .15 | .5 | 160 | 82% / 761 / 7.9 | 9.8 / 5.0 / .04 |
| **.25** | **.35** | **80** | **100% / 511 / 6.8** | 12.8 / 12.1 / .03 |
| **.25** | **.5** | **80（基线）** | **100% / 600 / 8.4** | 14.1 / 11.9 / .13 |
| .25 | .65 | 80 | 100% / 593 / 8.3 | 15.3 / 15.1 / .16 |
| .25 | .5 | 40 | 100% / 465 / 11.9 | 19.9 / 16.6 / .13 |
| .25 | .5 | 160 | 97% / 767 / 7.0 | 10.3 / 6.6 / .06 |
| .35 | .5 | 80 | 100% / 574 / 8.1 | 14.8 / 13.8 / .12 |
| .35 | .65 | 80 | 100% / 572 / 8.1 | 16.2 / 16.0 / .16 |
| .35 | .35 | 80 | 100% / 494 / 6.7 | 13.1 / 12.2 / .05 |

## 观察——方向稳，无唯一神参数

1. **退避上限cap是最稳定的旋钮**：cap40恢复最快但worsen伤最高（约17–25）；cap80折中（多数gain/loss下heal100%、worsen伤约13–16）；cap160把worsen伤降到约10–11、但heal清率掉到90–97%（gain.25/.5下.97，gain.15下.82–.93）、到清更慢（~65–760）。趋势在全部gain/loss下一致：**上限越大越防伤，越可能延迟/减少恢复**。
2. **trust_gain高一点→恢复更快/更稳**：gain.35时heal基本100%/到清494–574（loss≤.5,cap80），总伤6.7–8.1；gain.15时heal清率只有85–90%/到清630–675（cap80）；但worsen伤/clearances也稍高（gain.35/loss.65/cap80伤16.2、clear16.0）——更愿意信，恢复快也更容易受伤。
3. **trust_loss_mult大（受伤后没那么狠地降信任）**：heal清率/信任恢复更好（loss.65下heal97–100%、worsen终trust.1–.16，clearances多），但worsen受伤也高（gain.25/cap80: loss.35→12.8伤、loss.5→14.1、loss.65→15.3）。和S2-41的“太狠会锁死”一致，但太轻会更常再信/再伤。
4. **基线(.25,.5,cap80)不是唯一好点**：如(.25,.35,cap80) heal100%/伤6.8、worsen伤12.8（信任更冷、终trust.03）；(.35,.5,cap80) heal到清574/伤8.1、worsen14.8；各有取舍。没有任何一格同时heal100%+worsen伤<10（cap160才降到~10但heal受损）；**这是取舍面，不是待优化掉的bug**。
5. 稳健性结论：方向（cap↑→worsen伤↓/恢复↑难度；trust gain/loss↑→恢复/再伤↑）在27格里一致；基线不是碰巧一个幸运点，但也不能声称某个参数普适。仍玩具，参数域/剧本/20seeds有限；没有扫initial interval/backoff比值/更复杂线索。

## 能说明/不能说明

**能说明**：候选的定性权衡在信任增益、受伤损失、退避上限的27格网格中稳定复现；cap80是合理但非唯一折中；没有免费参数同时最大化恢复与最小化变坏时受伤。临时Stream快照的`use_metabolism/use_growth_drive`仍为False，不能靠改它们假装活体动力学。

**不能说明**：
- 不是活P2证据；无真实信任/欺骗/主观/安危；不推荐真实部署值。
- 网格只扫3×3×3、均值20/80、20seeds、heal/worsen两个人工剧本；未扫initial_interval/backoff/min_interval/EMA参数；未接真实Stream/记忆/语言；没有多线索/真实人。
- 不因基线在网格中尚可就把它接活P2；下一步仍应讨论/授权再考虑。

## 下一步候选

- S2-50：扫initial_interval/backoff比例，或收束成清晰的候选接口/文档；或只读检查活P2上游噪声/代谢开关后再决定影子是否值得继续（不猜、不改活P2）。仍隔离。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 44组全过
.\.venv\Scripts\python.exe tools\stage_ii_trust_robustness.py
```
结果JSON：`data/experiments/stage_ii_trust_robustness_results.json`（不入git）。
