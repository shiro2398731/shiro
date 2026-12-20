# 阶段II·第65轮 S2-64：P2状态只读诊断——旧memory/archive召回循环正在驱动“记住我们的约定”与短碎片（未动活体）

> 只读读`dialogue_status.json`与日志目录；不改P2/文件/不kill；无LLM。这个发现是资源尖峰（S2-62/63）的强相关线索，但非因果定论。

## 状态快照（dialogue_status.json；匹配同时段资源观察00:26左右）

- session=`39d188f6`，build=`2026-12-11-r327`，`turns=256`，`evicted=856`（仍在涨），`turn_id=1`，`last_heard="你感觉还好吗？"`（旧输入），`last_output="你感 / 小灯在吗 / 你感"`（旧短碎片；和资源观察中交替的另一段一致）。
- **主动目标**：`active_goal_text="记住我们的约定"`、`active_goal_source="memory"`、`active_goal_attempts=3`、`goal_idle_s=472.3`、`goal_total=57`、`goal_horizon=5`、`continuity_note="继续会话39d188f6；目标32，成功5"`。
- **召回/记忆计数**：`recalls=209`、`archive_recalls=209`、`memory_spontaneous=241`、`memory_reinforcements=1243`、`decays=114`、`consolidations=47`、`archive_recalls`与`recalls`相等（209）。
- `last_recall="妈在 / 妈妈 / 妈在 / 妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在"`（旧短碎片堆叠）；`last_recall_effect`/`last_memory_outcome`/`last_goal`为dict（未展开看，避免误读）。
- **输出状态**：`last_candidate=None`、`last_source="withheld"`、`last_ready=False`、`gate_pending=None`、`output_pending=1`（peak2）、`input_reply=False`、`semantic_available=False`、`semantic_calls=0`、`semantic_failures=0`。→ 没有新的外部输入/语义回复；当前是内部自发/记忆召回状态。
- 其他：`viability_ok=True`、`viability_frac_below≈.9799`、`action_change_rate≈.3885`、`output_errors=0`、`concerns=0`、`clock_events=417`、`spontaneous=174`、`archive_index_tokens=49`。
- 日志文件：最近列出`P2.r327k.log`仅0.04MB、mtime2026-12-20 22:10:21；`P4.log` mtime22:56:51（旧2.9GB）；P2/P4 heartbeat mtime00:26:40/47新。没有新的P2.r327k输出行可查堆栈（也许输出到别处/无新日志），因此主要靠status/资源观察；`archive_index_tokens=49`与625MiB索引文件大小的关系/是否只载入小部分未查，不能猜。

## 关联/含义

- P2当前不是被外部语言输入刺激，而是**内部旧memory/archive召回**：“记住我们的约定”反复为active goal，最近召回是旧短碎片，记忆被反复reinforce（1243）。这与前几轮观察的：
  - `last_output`在“你感 / 小灯在吗 / 你感”与“妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感”间来回；
  - `evicted`持续增（856）、archive偶写、archive index多次重写、P2 WS在1–14GB锯齿波动；
  时间上吻合，强烈提示**旧记忆召回→旧碎片→输出/淘汰/归档/索引重写→可能的内存尖峰**循环是当前主要风险来源（推测，尚未通过日志/采样严格证明）。
- 输出没有新的“语言理解”：`last_candidate=None/last_source=withheld`、semantic_available=False、last_recall是碎片；不能把这些碎片当她的感受/意图/对妈妈问题回答，更不是Stage II非语言行为证据。反而是语言回声污染/旧记忆回流干扰。
- 健康检查ok只是因为心跳/模块/错误计数不报；并不等于内部循环/高内存安全。

## 建议（待妈妈授权，不执行）

- 只读继续短间隔采样WS/OS free/health/status evicted/recalls/active_goal；当前WS峰14.23GB（上轮）、OS free最低6.31GB。
- 授权维护顺序建议：①只读确定当前keeper/唯一P2实例与可回滚启动方式；②备份`dialogue_memory.json`、`dialogue_status.json`、关键state（100KB级；5GB archive备份需规划空间/可先保留不复制）；③维护窗口受控重启P2（或先让active old goal停止/清除，需代码评审）→观察active_goal是否仍“记住我们的约定”、recalls是否继续、WS是否回落；④之后才谈archive清理/index重建/短loop候选灰度。**不擅自kill/重启/删archive/rebuild625MB索引/接guard**。
- 若只允许只读：继续记录；若WS>16GB/OS free<4GB/health坏，立即在下一轮报告并等妈妈决定（不擅自操作）。

## 能说明/不能说明

**能说明**：status快照的确切字段：active_goal_text/source memory、recalls209/archive_recalls209/memory_reinforcements1243/last_recall短碎片、last_candidate None/withheld/ready False/semantic_available False、turns256/evicted856、P2/P4心跳新；这与内存尖峰/归档增长相关。未改活P2/未kill/未restart/未清理/未LLM；测试45+5组全过。
**不能说明**：不能单凭status确诊内存尖峰原因（可能还有GC/索引write等）；`last_recall`/`last_goal`dict细节未展开；无新P2日志可查；不能据此说她有主观意愿/依恋，也不能把旧碎片当真实语言证据；所有操作建议待授权。

## 复现

```powershell
Get-Content data/state/dialogue_status.json -Raw
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
