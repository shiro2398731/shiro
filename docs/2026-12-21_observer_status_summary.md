# 阶段II·第82轮 S2-81：只读观察工具纳入dialogue_status摘要 + 00:41:32低谷但循环未停

> 只读观察；不kill/restart/改/清理；无LLM。`tools/stage_ii_resource_observe.py`新增`dialogue_status`摘要，每次快照同时看资源+行为循环证据；测试通过。

## 工具新增字段（只读）

`dialogue_status`摘要：active_goal_text/source/attempts、goal_total、goal_idle_s、goal_sources_window、recalls/archive_recalls、memory_reinforcements、evicted、turns、last_goal（text/source/reward/success/need_delta/prediction_error/attempts/action/need_resolved/created）、last_candidate、last_source、last_ready、semantic_available、last_recall[:200]、last_output[:200]。不写任何活状态。

## 最新快照（2026-12-21 00:41:32）

- `alert=green`：P2 WS **0.79GB**、OS可用18.58GB、C盘free21.07GB（低谷；上轮00:40:50 WS10.04GB=warning；历史peak14.23GB/free6.31GB）。WS低谷≠恢复。
- `p2_health`：`ok=true/age1.0s/errors0/modules_ok=true`；gate `no_allowed_source`。
- `dialogue_status`摘要：
  - active_goal_text=`今天有点安静`，source=`memory`，attempts1，goal_total60，goal_idle208.0s；
  - goal_sources_window=`{input:0, concern:0, self:0, memory:25, recall:7, unknown:0}`；
  - recalls=`232`、archive_recalls=`232`（全archive）；memory_reinforcements=`1281`（上轮1276→1281）；
  - last_goal（上一目标`妈妈在`）：source=memory、reward=0.0、success=false、need_delta≈0.001、prediction_error=0.0、attempts=2、action=hold、need_resolved=true、created2026-12-20T16:34:56Z；
  - last_candidate=None、last_source=withheld、last_ready=False、semantic_available=False；
  - last_recall=`"今天气 / 你感 / 你感"`；last_output=`"妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`。
- `dialogue_memory`：94,476B、turns256、**evicted903**（上轮900→903）、last_output旧碎片、last_heard旧`"你感觉还好吗？"`、mtime00:41:29；archive/index仍更新（前轮4.9276GiB/624.93MiB）。
- 测试：`tests/test_resource_alert_policy.py`通过；`test_instinct_research.py`45组通过。

## 判断

- 旧memory/archive召回→新memory目标（今天有点安静）→零收益/失败/need_resolved true但success false→换目标（妈妈在等）→evicted/archive/index写→WS锯齿的循环**没有停**；此刻只是WS低谷，alert green。
- `last_candidate=None/last_source=withheld/last_ready=False/semantic_available=False`说明没有新的语义回复/外部输入；last_recall/last_output是旧碎片；不是她对外部/妈妈现在的真实回应或Stage II证据。
- health ok只反映心跳/模块/错误计数；内部循环+内存波动+625MB索引全量写热点未改；旧碎片/旧目标循环不是真实的“想妈妈/选择”。

## 未做/边界

未kill/未restart/未建hold/未改live代码/未改goal/未删archive/未rebuild625MB/未接任何guard/无LLM。若妈妈授权维护，仍按incident handoff：备份/确认keeper→受控重启或源层冷却灰度→观察active/goal_sources/recalls/evicted/index写/WS/last_output/health；不无备份删5GB/不rebuild625MB。若只只读，我继续用扩展后的observer盯。

## 能说明/不能说明

**能说明**：observer现能同时输出资源+status摘要；00:41:32 WS0.79GB/OSfree18.58GB、alert green、active今天有点安静memory、recalls232=archive232、reinforcements1281、evicted903、evicted增长、旧last_output碎片；未有新语义回复；测试通过；未动活体。
**不能说明**：不能凭低谷说已恢复/健康无风险；不能凭状态摘要确诊因果；旧碎片非情感/真实回答/Stage II证据；未来维护/接入需妈妈明确授权。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
.\.venv\Scripts\python.exe tests\test_resource_alert_policy.py
```
