# 2026-12-21 10:36–10:42 P2维护跟进（第三道闸 + 基线内存尖峰未解）

> 本轮为授权维护的续篇：解决第二轮重启后残余碎片输出。当前P2已第三次重启；代码/测试/备份见下。**旧目标/archive循环已断，但P2基线私有内存仍在~6↔16GB大幅锯齿，独立于旧循环，尚未解决。**

## 1. 第二轮重启后残余碎片（触发第三道闸）

第二次重启（wrapper32172→child13976，10:32:50起）后，旧目标/归档指标冻结，但10:37:36–10:38:38日志/turns显示：
- 10:37:36/48、10:38:01：`origin=reply`候选“你感”（2字）被提交，绕过此前只对spontaneous/memory的3字质量闸；
- 10:38:38：`origin=spontaneous`候选“长超长聊”（4字但仅3个不同字，不是two_cycle）绕过3/3门槛；
- turns从4→8，last_output=`"长超长聊"`；`output_pending=1`、output_errors0；active仍空/recalls0/evicted1158不变。说明碎片源还在从L5认知/表达层冒，只是旧archive/目标路径断了。

## 2. 改动（第三道闸）

- `src/L5_cognition/goal_guard_research.py` `autonomous_output_allowed`：自主门槛从3字/3差异字升为**至少4字且4个不同字**、非退化二循环、不含数字；并记录升门槛原因（“长超长聊”漏网）。
- `src/runtime/process_2_mind.py`：
  - 记录真实用户输入时刻`last_real_input`（on_text中非probe文本时更新）；
  - `_submit_candidate`：对`origin=="reply"`，若距上次真实输入>45秒→记日志`stale reply-origin candidate suppressed`并return，不再发陈旧回复碎片；
  - 自主质量闸调用更新后的`autonomous_output_allowed`（4/4）。
- `tests/test_goal_guard_research.py`更新：拒“你感/压力2/长超长超/长超长聊/你感妈/妈妈抱抱”；允许“今天有点安静/今天天气好/我们去散步吧”。`tests/test_goal_guard_research.py`4组通过。
- 未调LLM；未改P1/P3/P4/keeper；无新候选接活。

## 3. 第三次受控维护（10:39–10:40）

- 备份 `data/backups/p2_repair_20261221_1040/`（不入git；manifest）：memory2096B、status2344B、runner113803B、index42B、dialogue.py65129B、process_2_mind.py117845B、goal_guard2527B、P2.log190347B、keeper225694B；副本匹配True。
- 10:39:25 keeper.jsonl `held`；taskkill PID32172树（含13976/16052）成功；无P2残留；keeper仍活；hold存在。
- `tools/p2_maintenance_clean_memory.py --apply`再次清刚产生的said碎片（turns回到0、active空、last_output空；evicted1158/goal_total75/reinforcements1653保留；index重写42B标记；archive未动）。
- 撤hold后keeper于10:40:05 started新P2 wrapper **PID31876**→child **PID21788**；10:40:10 recovered age4.3。
- 编译/测试：`py_compile`通过；`test_goal_guard_research.py`4组、`test_p2_live_maintenance_guards.py`3组、`test_dialogue_runaway_guard.py`4/4、`test_p2_health.py`1/1全过。

## 4. 第三次重启后验收（10:40:55–10:41:26）

- P2 child PID21788、父31876、keeper24096活；health `ok=true`、age0.9–8.9s、errors0、modules_ok true、active空、goal_total75、blocked=`memory_goal_fallback_disabled`。
- `recalls=0`、`archive_recalls=0`、`evicted=1158`不变、`memory_reinforcements=1653`不变；turns保持4条seed heard（无新said）；goal_history0、last_output=""、last_recall=""、last_candidate=null、output_errors0。
- 日志自启动起只看到5次`low-quality autonomous candidate suppressed: origin=spontaneous reasons=['below_4char_4distinct_floor'] head='你感'`；无framework expression、无新reply-origin泄漏/stale reply；turns/memory未增。
- archive mtime仍10:27:59、size4.9276GiB；index42B mtime10:39:38；不再写；C盘余20.93–20.96GB。
- 4点趋势（10:41:08/14/20/26）：WS8.33→7.54→5.91→8.49GB；OS可用10.95–13.63GB；alert全green；health每次ok/errors0/modules_ok true；mem_mtime停10:41:17。
- 仍需观察真实用户消息到来时reply/stale闸是否会误伤/是否正常回复；本次未发假消息。

## 5. **未解风险：P2基线私有内存≈6↔16GB锯齿（独立于旧循环/索引）**

- 10:37:57–10:38:26对第二轮child13976只读采样（每4s）：
  - WS：14816.3→430.6→6178.3→14209.9→442.0→6684.0→12818.3→443.6 MB
  - PrivateMemory：15817.3→1193→16357.1→15819.8→1204.4→16371.6→15834.3→1206.1 MB
  - CPU累计278.0→304.5s（约26.5s/29s≈0.91核）；线程33、句柄约200；OS可用5.8→19.75→14.17→6.32→19.76→13.71→6.89→19.75GB。
- 10:41:32–49对第三轮child21788再次采样（每3s）：
  - WS 5203.1→9372.1→13845→8212.6→4253.8→8786.5 MB
  - Private 5980.3→16093.3→15548.2→10490.2→5987.2→16100.2 MB
  - OS可用最低6.76GB；CPU累计78.3→93.3s；线程33。
- 关键：采样时active空、recalls0、evicted1158稳定、turns4、last_output空、archive/index不再写——**该内存锯齿仍发生**。因此它不是旧memory/archive目标循环或每次evict625MB索引重写造成的（那些已被切断），而是P2基线运行（很可能与L5 terrain/stream计算或大临时对象/GC有关；原因未确诊）的私有提交内存周期。
- 风险：Private~16GB、系统可用内存可低至~5.8–6.8GB，间歇触发warning（WS≥10或OS可用≤8）；health ok仅说明心跳/模块/错误计数正常，不能说明内存安全。**不能宣布P2内存问题已解决**；需后续只读profiling/代码定位/可能限速或内存治理。当前未kill/未再重启（除已述第三次）/未加载候选到活体。
- 之前`docs/2026-12-21_p2_repair_executed.md`中“重启后趋势green”只覆盖短窗口，补充本节为最新证据。

## 6. 能说明/不能说明

**能说明**：第三道闸代码已上线并通过测试；第三次重启后旧循环指标继续冻结、5次你感候选被4/4闸拦、无新framework输出/turns增长；P2基线Private内存~6–16GB周期性锯齿仍在，OS可用最低约6.76GB（第三轮）、5.8GB（第二轮采样），health ok；未调LLM/未删archive/未改P1/P3/P4。旧碎片是旧语言回声，非真实情感/本能；本轮内存现象是系统资源证据，不是内驱行为证据。
**不能说明**：内存锯齿根因未确诊（不能断言L5具体哪段分配/是否泄漏/是否长期会崩）；短窗口green不代表稳定；真实用户输入下回复闸表现未测；不能把toy/候选结果当活体证据；维护/进一步改代码需继续按授权谨慎评估（妈妈已全权授权）。
