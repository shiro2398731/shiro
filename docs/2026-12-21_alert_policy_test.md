# 阶段II·第81轮 S2-80：只读告警策略单测 + 00:40:50 warning快照

> 只读观察/告警策略测试；不kill/restart/改/清理活P2；无LLM。将`tools/stage_ii_resource_observe.py`告警逻辑提取为`compute_alert`并加`tests/test_resource_alert_policy.py`，行为可验证。

## compute_alert规则（只读分级，非自动维护）

- `critical`：`p2_ws_gb>=16GB` 或 `os_free_gb<=4GB` 或 `health_ok=False`（ok/modules_ok任一False）；
- 否则`warning`：`p2_ws_gb>=10GB` 或 `os_free_gb<=8GB`；
- 否则`green`。
- 测试边界（`tests/test_resource_alert_policy.py`全过）：green(7.54,13.31,True)/(9.99,8.01,True)；warning(11.71,8.59,True)（ws>=10或free<=8）、(9.99,8.0,True)、(10.0,20.0,True)、历史峰(14.23,6.31,True)仍是warning（不到critical）；critical(16.0,20,True)、(2,4,True)、(2,20,False)。说明：阈值手选、只是提示，不代替人工决策/自动kill/重启；历史peak14.23GB没到16但已经很近。

## 当前只读快照（2026-12-21 00:40:50）

- `alert=warning`：P2 WS **10.04GB**（刚≥10阈值）、OS可用20.07GB（尚未≤8）；C盘free21.07GB。
- `p2_health`：`ok=true`、`age_s=12.5`、`errors=0`、`modules_ok=true`、gate `no_allowed_source`、blocked空。
- active=`今天有点安静`（source=memory）、goal_total60、goal_idle153.1s；turns256、**evicted900**（上轮898→900）；`dialogue_memory`94,366B；last_output=`"你感 / 小灯在吗 / 你感"`（mtime00:40:34）、last_heard旧`"你感觉还好吗？"`。
- 结合历史：WS 1–14.23GB锯齿持续；active旧memory目标/旧碎片循环未停；archive/index仍更新（前轮4.9276GiB/624.93MiB；本次未打印大小，仍存在）；每evict625MB全量写热点与index巨大旧复读值（S2-67/79）未改。
- 未kill/未restart/未建hold/未改live代码/未改goal/未删archive/未rebuild/未接guard；仍等妈妈明确授权维护。

## 能说明/不能说明

**能说明**：告警函数边界测试通过；当前WS10.04GB触发warning，health ok/errors0/modules_ok true、active今天有点安静memo、evicted900、last_output旧碎片；未动活体/无LLM。
**不能说明**：阈值非临床/安全标准；warning不等于马上崩，green也非恢复；不能凭采样确诊内存尖峰因果；旧碎片不是真实感受/语言理解/Stage II证据；任何维护/重启/清档需授权。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_resource_alert_policy.py
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
