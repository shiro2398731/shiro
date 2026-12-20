# 阶段II·第79轮 S2-78：源层策略候选在真实status上的只读干跑——判closed_loop，但未接活

> 只读干跑：读取当前`dialogue_status.json`快照并调用候选纯函数`memory_goal_decision`；**不选/start/settle任何goal、不写status/live、不kill/restart**；无LLM。工具 `tools/stage_ii_source_policy_dryrun.py`；JSON `data/experiments/stage_ii_source_policy_dryrun.json`。

## 干跑结果（当前真实status副本）

- live：`active_goal_text="今天有点安静"`、`active_goal_source="memory"`、attempts1、goal_total60、goal_idle73.4s；`goal_sources_window={input:0,concern:0,self:0,memory:25,recall:7,unknown:0}`；recalls=archive_recalls=228；memory_reinforcements=1276；evicted=896；last_output=`"你感 / 小灯在吗 / 你感"`；last_heard旧`"你感觉还好吗？"`；last_goal（上一目标`妈妈在`）reward0.0/need_delta0.001/success false/action hold。
- **候选决定**：`closed_loop=True`, `allow_memory_goal=False`, `suggested_action="quiet_or_rest"`, reason `memory_recall_only_no_external_self_concern`，counts(0,0,0,25,7)。
- 即：按S2-74源层候选，此刻就不该再从旧memory/recall选/继续主动goal；应冷却/安静等真实输入。但实际P2仍在active“今天有点安静”且会换新旧memory目标（前轮“妈妈在”→“今天有点安静”），因为**候选未接入活体**；没有改任何活代码/状态。

## 当前资源（00:39:19，只读）

- `alert=green`：P2 WS **1.24GB**、OS可用20.12GB（低谷；此前00:38:29曾WS11.71GB/可用8.59GB warning、00:31:34 12.26GB、00:25:54 14.23GB）；C盘free21.07GB。
- health `ok=true/age0.2s/errors0/modules_ok=true`；active=`今天有点安静`(memory)、goal_total60、goal_idle73.4s；memory94,439B/turns256/**evicted896**（上轮893）；last_output=`你感 / 小灯在吗 / 你感`（mtime00:39:17）。
- → active旧memory目标依旧存在；WS低谷≠恢复；历史锯齿/全量索引写热点与循环均未改。

## 结论/下一步

- 源层候选能在真实窗口上正确判定closed loop并建议quiet_or_rest；S2-71文本守卫只挡3/180、S2-74源层是必须的；S2-68索引节流解决625MB per-evict重写；三者都未接活，需妈妈授权/备份/评审/维护窗口/回滚。
- 仍不kill/restart/hold/改live代码/改goal/删archive/rebuild/接guard；只继续只读观察，警告WS>=10或OSfree<=8（曾触发warning），critical WS>=16/free<=4/health坏。
- 若你授权：按`2026-12-21_p2_incident_handoff.md`先备份/确认keeper→受控维护或源层冷却灰度→观察active/goal_sources/recalls/evicted/index写/WS/last_output/health；不无备份删5GB/不rebuild625MB。

## 能说明/不能说明

**能说明**：源层候选在真实status窗口上输出closed_loop/quiet_or_rest决定（只读、未执行）；当前live仍有memory目标active、旧碎片last_output、evicted896、WS低谷1.24GB/历史peak14.23GB；未动活P2/无LLM；测试通过。
**不能说明**：未验证接入后效果/副作用（可能长期安静）；不能诊断尖峰唯一因果；不是情感/语言理解/Stage II证据；health ok≠安全；任何维护需授权。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_source_policy_dryrun.py
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
