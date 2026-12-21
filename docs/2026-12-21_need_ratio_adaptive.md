# 阶段II·第98轮 S2-95：动作耗能/休息恢复比的多信号自适应安全floor（隔离玩具；不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。`need_priority_research.py`新增`adaptive_ratio`策略与`action_loss_ema`；`tests/test_need_priority_research.py` 6组全过（新增ratio自适应）。每工况20 seeds×300步，初值/漂移噪声同前。

## 机制

- 除`rest_gain_ema`（只在休息前E<.9时更新，防满值截断误学）外，新增`action_loss_ema`：对非休息动作（soothe/explore），若动作前E<.95，observed_loss=clamp(0,.4,动作前E−动作后E)，`action_loss_ema=.85*ema+.15*observed_loss`。
- 风险比 `ratio = action_loss_ema / max(.01, rest_gain_ema)`。
- `adaptive_ratio`：`override = clamp(.18 + 0.5*max(0, ratio−.55), .18, .42)`；E<override→rest；否则同urgency(.30/.70/.75)仲裁。只用数值历史/状态，无词/无LLM。

## 结果（20 seeds均值；与urgency(.18)、固定保守override(.35)对照）

| 工况 | 策略 | 终张力 | 低能步 | 高张力步 | 未满足积分 | 崩溃 | ema gain / loss |
|---|---|---:|---:|---:|---:|---:|---|
| base | urgency(.18) | .242 | .05 | .10 | .028 | 0 | — |
| base | **adaptive_ratio** | **.242** | **.05** | **.10** | **.028** | 0 | .148/.073 |
| scarce_rest | urgency(.18) | .242 | .90 | .10 | .030 | 0 | — |
| scarce_rest | **adaptive_ratio** | **.242** | **.20** | **.10** | **.046** | 0 | .060/.093 |
| high_cost | urgency(.18) | .242 | 1.10 | .10 | .030 | 0 | — |
| high_cost | urgency(.35固定) | .242 | .45 | .20 | .061 | 0 | — |
| high_cost | **adaptive_ratio** | **.242** | **.65** | **.15** | **.041** | 0 | .150/.113 |
| scarce_tension | urgency(.18) | .266 | 2.00 | .10 | .053 | 0 | — |
| scarce_tension | urgency(.35固定) | .266 | .10 | .30 | .150 | 0 | — |
| scarce_tension | **adaptive_ratio** | **.266** | **.20** | **.15** | **.129** | 0 | .075/.115 |
| harsh_tension | urgency(.18) | .310 | .45 | .15 | .059 | 0 | — |
| harsh_tension | **adaptive_ratio** | **.310** | **.40** | **.15** | **.059** | 0 | .149/.083 |

- base不动：ratio .49<.55，override保持.18；低能.05/张力.24/unmet.028同激进urgency。
- scarce_rest：ratio~1.56→override提高，低能步.90→**.20**；终张力/unmet仍很低(.24/.046)。
- high_cost：loss_ema .113、ratio~.75→override提高，低能1.10→**.65**，但仍差于固定保守.35的.45；高张力步.15<.20、unmet.041<.061，是偏激进/保守之间的折中。
- scarce_tension：低能2.00→**.20**；高张力步.15（保守.35=.30）、unmet.129（激进.053/保守.15）→更平衡。
- **仍力不从心**：harsh_tension是张力漂移太快而非耗能/恢复比失衡（ratio仅.56刚过阈值），低能只.45→.40、高张力步.15/unmet.059同激进urgency；不解决张力驱动压力。需要另外监测tension增速/relief成本（下一步可试）。
- 测试6组：base近似不变、坏恢复/high_cost/稀缺+张力各断言；n=20均无崩；参数k=.5手选（k=.8更保守、低能更低但highT/unmet更高；未作为推荐值）。仍玩具/单一环境/非她本人证据/未接活P2。

## P2只读简查见本轮工具输出（第五轮修复后持续稳定）

（本轮会再跑observer记录；此前10:51:31：child31720 WS0.15GB/OSfree20.60GB alert green；health ok age0.6 errors0/modules真 active空；turns4/evicted1158/recalls0/last_output空；archive-index冻结。）

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_need_priority_research.py   # 6组全过
```
