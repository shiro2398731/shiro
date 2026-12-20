# 阶段II·第71轮 S2-70：P2旧memory/archive目标循环的只读链诊断（未修改活体）

> 只读`dialogue_status.json`/资源采样；不改P2/文件/不kill/不重启；无LLM。证据比S2-64更细，指向一个“archive召回→旧碎片目标→零收益失败→继续召回/淘汰”的闭环（强相关；仍非侵入式确诊）。

## 只读状态（00:32左右；resource at00:32:19）

- **active goal**：`active_goal_text="长超长超"`，`source="memory"`，`goal_idle_s≈92.6`，attempts2，goal_total58。
- `last_goal`详情：`text="长超长超"`, `before=13896.8039`, `need_before=13.9199`, `need_after=13.9199`, `need_delta=0.0`, `prediction_error=0.0`, `reward=0.0`, `success=false`, `need_resolved=false`, `action="hold"`, `source="memory"`, `created="2026-12-20T16:30:30.698225+00:00"`（本地00:30:30）。→ 这个目标从旧memory选出的4字碎片；尝试后没有任何need/预测/奖励变化，失败。
- `goal_selection`：`chosen="长超长超"`, `pool=7`, `blocked={"invalid":1006,"recent":176,"preset":0}`（大部分候选被invalid/recent拦了，但仍有pool7提供旧memory目标）。
- `goal_sources_window`：`input=0, concern=0, self=0, memory=25, recall=7, unknown=0` → 最近目标来源中**没有任何外部输入/关怀/自我目标**，全是memory/recall旧内容。
- **召回全部来自archive**：`recalls=217`、`archive_recalls=217`（每次召回都是archive recall）；`memory_reinforcements=1258`（上轮1243又+15）；`evicted=873`（上轮871，继续增长）；`last_recall_effect={"before":10,"after":10,"activation":1.0}`；`recall_step_effect` before/after speed≈.554435→.554056（delta -0.00038）、`action_changed=false`、`reinforced=0`；`last_memory_outcome={"text":"长超长超","reward":0.0,"window":5}`。
- `last_output="妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`（旧短碎片）；`last_heard="你感觉还好吗？"`（旧输入）；`continuity_note="继续会话39d188f6；目标32，成功5"`；`archive_index_tokens=49`。
- 资源：00:32:19 P2 PID5728 **WS1.96GB**、OS余20.19GB；前几秒00:31:34 WS12.26GB/OS余8.13GB；health ok age15.2s/errors0/modules_ok true；active=长超长超（memory）idle92.6s；C盘free21.08GB。→ 内存仍在1–14GB锯齿，health绿但loop持续。

## 链条（基于只读证据的推测/结构化）

1. **外部输入缺失**（last_heard旧、goal_sources input/concern/self=0）且语义层不可用（前轮semantic_available=False）；
2. P2的goal pool主要从memory/recall取（memory25/recall7）；`recalls==archive_recalls==217`说明archive召回是主来源；
3. archive里是5GB旧复读碎片（S2-53~55只读采样）；archive recall反复把旧碎片带入goal候选；goal_selection选出的“长超长超”是旧碎片；
4. goal尝试后reward0/need_delta0/success false/hold，但P2仍继续产生新goal/记忆强化（memory_reinforcements增加）、输出旧碎片、淘汰旧turn（evicted↑）、写archive/index（625MB全量重写，S2-67）；
5. 每次evict触发625MB索引全量json序列化写入→TS尖峰1–14GB/OS可用降至6–8GB→写完释放回落；循环持续。
- 这是“旧记忆自我喂养/自我召回”的闭环；不是她对外部世界或妈妈当前话语的理解/反应，也不是Stage II内驱证据。它既可能是旧碎片被reinforce的动机—目标机制，也可能有其它内部自发性；需要进一步只读日志/profile/代码审查确认。

## 只读修复方向（仅提案，未改任何活代码/未接guard）

A. **打断循环**：在明确授权下，清除/重置active goal（memory碎片），并暂停“从旧memory/archive生成主动goal”或提高goal有效性门槛；没有外部输入时不反复从旧archive选碎片目标；允许安静休息而非不断自发起目标。需审阅goal selection/关联代码与安全回滚。
B. **治理旧archive/记忆**：archive旧复读不进入recall/goal池（短loop/旧长串过滤、去重/白名单/年龄权重）；archive容量/轮转/压缩；625MB索引需节流/截断（S2-68候选类）。
C. **只读灰度验证**：先只读记录当前机制；任何修改需备份、评审、测试、维护窗口、可回滚；不直接kill/删5GB/rebuild625MB。
D. **不要把旧碎片当她的“依恋/想妈妈/本能”证据**：这些主要由archive recall/goal loop驱动；StageII候选/影子证据分层不变。

## 能说明/不能说明

**能说明**：只读status快照精确显示active goal/来源/零改变/recall全部archive/强化增加/evicted增加/last_output旧碎片；当前资源WS1.96GB（此前12.26GB尖峰），health ok；未动活P2/未kill/未重启/未清理/无LLM；测试（instinct45+short_loop5+index_policy3）全过。
**不能说明**：未读关联代码路径并内存profile，无法最终确认goal被选/强化/索引内存尖峰的完整因果；不能凭status断言主观“执念/情感”；不能直接操作；health ok≠无风险；old fragments不是真实回答/非语言证据。

## 下一步

- 若妈妈授权：按A/B的候选修复方案准备评审/备份/受控维护；若只允许只读：继续采样WS/health/status，警戒WS≥16GB/OSfree≤4GB/health异常，保存记录，不操作。

## 复现

```powershell
Get-Content data/state/dialogue_status.json -Raw
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
