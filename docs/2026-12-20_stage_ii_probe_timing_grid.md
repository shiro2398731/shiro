# 阶段II·第51轮 S2-50：初始试探间隔 × 退避倍数网格（玩具候选；仍不接活P2）

> 玩具模型，不是活P2；无字/LLM。S2-49确认cap80折中；本轮扫**初始试探间隔 initial_interval ∈{10,20,40} × 失败退避倍数 backoff ∈{1.5,2,3}**（max_interval固定80、trust_gain=.25、trust_loss_mult=.5），在heal/worsen × 安全窗均值20/80、20seeds/格；看基线 initial20/backoff2 是否只是好运。仍纯函数，不接活P2。

## 方法

`instinct_research.simulate_adaptive_probe_trust(mode='heal'|'worsen', mean_safe_window=20/80, initial_interval=10/20/40, max_interval=80, backoff=1.5/2/3, trust_gain=.25, trust_loss_mult=.5, seed)`；其余同S2-45：试探失败→interval=min(80, interval×backoff)，成功→reset initial（或回固定initial）；heal/worsen剧本同前；20seeds×2mean=40条/格。无字/LLM。

## 结果（40条/格均值）

| 初始interval | backoff | heal清率/到清/总伤 | worsen总伤/clearances/终interval/终trust |
|---:|---:|---|---|
| 10 | 1.5 | 100% /411 /8.05 | 23.6 /21.0 /58.5 / .026 |
| 10 | 2 | **100% /452 /7.45** | **17.3** /17.0 /62.5 / .060 |
| 10 | 3 | 97.5% /443 /6.85 | 15.1 /15.3 /68.5 / .073 |
| 20 | 1.5 | 95% /506 /8.9 | 17.0 /15.3 /65.3 / .074 |
| **20** | **2（基线）** | **100% /600 /8.4** | **14.1 /11.9 /64.5 / .126** |
| 20 | 3 | 95% /609 /8.9 | 13.9 /12.5 /74.5 / .077 |
| 40 | 1.5 | 90% /577 /8.8 | 13.3 /8.7 /72.5 / .078 |
| 40 | 2 | 92.5% /611 /8.6 | 12.6 /6.6 /77.0 / .085 |
| 40 | 3 | 92.5% /611 /8.6 | 12.6 /6.6 /77.0 / .085 |

- **初始interval更小(10)**：试探更勤，heal恢复更快（约452试 vs600）、heal总伤更低(7.45 vs8.4)，但worsen伤更高（17.3 vs14.1）、clearances更多——更常试，恢复快也更常挨假安全伤。
- **初始interval更大(40)**：worsen总伤更低(12.6)、clearances少(6.6)，但heal清率掉到90–92.5%、更慢(577–611)；更保守、更少恢复机会。
- **backoff倍数1.5/2/3**：在cap80下差异不大；20/2与20/3的worsen伤相近（14.1 vs13.9），3略保守（heal清率95% vs100%）；10/1.5worsen伤最高23.6。倍数2仍是合理折中。
- 基线(initial20,backoff2,cap80,trust.25/.5)不是唯一好点：10/2恢复更快但worsen更早伤；40/2更防worsen但恢复差；20/2在“heal全恢复+较低于初10的worsen伤”之间折中，定位与S2-49一致。
- 没有免费最优；参数面是连续的取舍。仍玩具/参数域有限（未扫trust相关/最小间隔/更多窗分布）。

## 环境/健康检查（本轮）

- 活P2 `tools/p2_health.py` 尾部：`"ok": true`、`"modules_ok": true`（只读，未动活体）。
- C盘：free≈**21.11GB**，used≈931.6GB（磁盘仍偏紧，后续需关注日志/旧文件；本轮没清理）。
- 未改动活P2/Stream/记忆/对话/服务；无LLM参与认知。

## 能说明/不能说明

**能说明**：在候选里，初始试探频率与退避倍数是连续旋钮：更勤→heal恢复快但worsen更伤；更疏→worsen少伤但heal恢复慢/少；基线20/2/80是折中而非唯一最优。P2健康只读检查通过、磁盘仍紧。

**不能说明**：
- 不是活P2证据；无真实信任/欺骗/主观；不推荐真实部署参数。
- 网格仅3×3、均值20/80、20seeds、人工heal/worsen剧本；未扫更多随机窗分布/多线索/真实身体；未接Stream/记忆/语言；不因基线尚可就改活P2。
- 磁盘偏紧未处理；没清理任何日志/备份，避免影响活体；需后续只读盘点/经授权再清理。

## 下一步候选

- S2-51：把这套候选（homeostatic A/B + 安全线索 + 信任/试探/退避）收束成一个清晰接口/README，或只读盘点活P2上游噪声/代谢开关判断影子是否继续；仍不接活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 44组全过
.\.venv\Scripts\python.exe tools\stage_ii_probe_timing_grid.py
```
结果JSON：`data/experiments/stage_ii_probe_timing_grid_results.json`（不入git）。
