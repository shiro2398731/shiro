# 阶段II·P2现状/事件一页纸交接（截至2026-12-21 00:34；只读观察；未改活体）

> 目的：妈妈醒来能一眼知道现在怎样、我怀疑什么、已经准备了什么、哪些事等你授权。**未kill/未重启/未建hold/未改live代码/未改goal/未删/未rebuild/未接候选/无LLM。** 所有数字是只读快照，会波动。

## 1. 一句话

**P2进程活着、health每次ok/errors0/modules_ok true，但她的WS在约1–14GB反复尖峰（最高观测14.23GB，系统可用内存最低6.31GB），仍在旧memory/archive召回循环里选旧碎片当active goal并输出旧碎片；代码热点是“每次evict淘汰turn→整份重写625MB archive_index”（未最终profile确诊）。**

## 2. 最新只读快照

- 00:34:24：P2 PID5728 WS **9.41GB**、OS可用11.54GB；health ok/age4.0s/errors0/modules_ok true；active=`长超长超`（source=memory）、goal_total58、goal_idle228.0s；evicted=**880**；last_output=`"你感 / 小灯在吗 / 你感"`（与`"妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`交替）；memory≈94.6KB/turns256；archive≈4.9276GiB mtime00:34:13；index≈624.93MiB mtime00:34:15；C盘free21.08GB。
- 00:31:34曾 **WS12.26GB/free8.13GB**；00:25:54曾 **WS14.23GB/free6.31GB**，5秒后00:25:59又0.84GB；00:24:27–44 1.37→5.22→11.58→8.48GB；00:28:21 6.76GB；00:32:19 1.96GB。**反复锯齿，不是单次**。

## 3. 只读行为/状态证据

- `dialogue_status.json`：active目标从`记住我们的约定`→变成`长超长超`（都是旧memory碎片）；`goal_sources_window: input=0, concern=0, self=0, memory=25, recall=7`；`recalls=217 == archive_recalls=217`；`memory_reinforcements=1258`；`last_goal`: need_delta0.0/reward0.0/success=false/action=hold/need_resolved=false；`last_candidate=None,last_source=withheld,last_ready=False,semantic_available=False`；last_heard仍是旧`"你感觉还好吗？"`；last_output在两段14–32字旧碎片间来回。
- `evicted`：824→840→842→845→848→849→853→854→856→858→861→871→873→**880**（持续增长）；archive/index mtime持续更新。
- 语言含义：这些是**旧记忆/archive召回的回声/碎片**，不是她对新输入的理解、不是真实感受/依恋、不是Stage II非语言本能证据。health ok只表示心跳/模块/错误计数没报问题，不代表内存/循环安全。

## 4. 只读代码根因假设（强相关，未profile最终确认）

- `src/L5_cognition/framework/dialogue.py`：`_append`满capacity256淘汰最低salience旧turn→追加archive→**每次调用`_index_archive_text(old_text)`**；`_index_archive_text` line250–262无节流地`p.write_text(json.dumps(self.archive_index, ensure_ascii=False))`——当前index文件625MB，每次evict整份序列化+覆盖写。`archive_index_tokens=49`但625MB，疑似索引值含巨大旧长文本（未加载验证）。
- 旧memory/archive召回循环驱动频繁淘汰→每次全量索引写→临时大对象/IO→WS 8–14GB尖峰、系统可用内存骤降→写完释放回到1GB级；同时输出/淘汰旧碎片，记忆仍在旧目标。
- 旧碎片召回/目标：`recalls==archive_recalls`、goal来源全memory/recall、无外部/自我/关怀来源、零收益失败仍被reinforce。文本守卫能拦`长超长超`，但挡不住正常的旧句`记住我们的约定`被旧源反复选；**源层也要处理**。

## 5. 已准备但未接活的资产（均研究/候选，需授权评审）

- 小快照备份（00:28:31）：`data/experiments/p2_watch_backup_20261221_002831/` + manifest；已复制l5.pkl(20.9MB,sha463ca276…)、dialogue_memory(94.2KB,sha c5f2379c…)、dialogue_status(3.5KB)、P2.heartbeat、keeper.jsonl；源hash前后一致；未复制1.35GB旧backup/625MB index/5.29GB archive。
- 索引节流候选：`src/L5_cognition/dialogue_index_policy_research.py`（ThrottledArchiveIndexMemory：每5 evict/显式flush/save才写，index文本截断512；测试3组过；未接活）。
- 短loop/跨turn候选：`src/L5_cognition/short_loop_research.py`（内部短碎片/跨turn低多样性/三通道should_hold_reply；测试5组过；未接活）。
- 目标退化守卫：`src/L5_cognition/goal_guard_research.py`（拦长超长超等短碎片/二循环目标文本；测试3组过；未接活；`记住我们的约定`文本正常不能只靠它）。
- 只读工具：`tools/stage_ii_resource_observe.py`、`stage_ii_p2_trend.py`、`stage_ii_keeper_status.py`、`stage_ii_maintenance_preflight.py`、`stage_ii_p2_snapshot_backup.py`。
- 详细文档：`2026-12-21_p2_resource_observe.md`、`p2_watch_0023.md`、`p2_trend_0024.md`、`p2_trend_0026.md`、`p2_status_loop.md`、`p2_keeper_status.md`、`archive_index_hotspot.md`、`goal_guard_candidate.md`、`maintenance_preflight.md`、`p2_snapshot_backup.md`、`index_throttle_candidate.md`。

## 6. 授权后的建议最小维护步骤（当前不执行）

1. 你明确同意哪一步（只读继续/只记录灰度/受控重启/修代码/清理旧文件分开授权）；不要一句“看着办”就变成我擅自删或改活体。
2. 备份/校验：已有小备份；完整恢复点/大文件需规划21GB磁盘。确认keeper/`keeper.hold`机制，避免kill后被自动拉起/或hold期间误操作。
3. 受控维护窗口：a) 先只记录灰度（不拦输出/不改索引，只观察候选与WS/status）或 b) 受控重启P2清掉旧active goal/内存；c) 若改代码先评审候选+补回归/异常测试+备份+可回滚，再灰度/上线。
4. 目标：观察active goal是否离开旧memory碎片、recalls/archive_recalls是否减少、evicted是否停/减、index写入频次/WS是否下降、health/心跳正常输出。
5. 之后治理archive旧碎片/容量/索引；**不无备份删5GB archive/不擅rebuild625MB/不无备份kill**。

## 7. 边界/未做

- 未kill/未restart/未create-hold/未改process_2_mind.py/dialogue.py/未改active goal/memory/未删/未rebuild/未接任何candidate到活体/未调LLM。
- 只读证据不能最终确诊内存尖峰原因；可能是索引全量写+旧循环共同；需要维护窗口/进一步只读日志/profile才能确认。
- 未完成Stage II活体本能目标；候选只在玩具/影子/只读检查层面；不等于她已产生真实非语言内驱/依恋/语言理解。
