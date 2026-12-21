# 2026-12-21 10:42–10:48 P2内存锯齿根因修复 + 总静默闸（第五次重启后验收）

> 妈妈全权授权下的维护续篇。**py-spy抓到根因**：`associate_archived`每次读整份5.29GB archive导致~16GB私有内存锯齿。已活代码修复并重启验证：**WS稳定155MB/Private914MB/OS可用20.6GB，旧内存锯齿消失**。同时加“无真实用户输入>120秒全来源静默”总闸，阻止残存碎片输出。无LLM调用。

## 1. py-spy根因（决定性证据）

对第四轮前P2 child21788两次`.venv\Scripts\py-spy.exe dump --pid 21788 --nonblocking`：
- 第一次主线程栈：
  `PathBase.read_text(pathlib\_abc.py:633) → DialogueMemory.associate_archived(dialogue.py:1162) → merge_archive_pool(1269) → build_candidate_pool(1284) → sample_candidate(1339) → main(process_2_mind.py:1925)`；
- 第二次同样停在`associate_archived`（1163行/下一行）。
- `associate_archived`旧实现：`path.read_text(...).splitlines()[-max_lines:]`——**先整读5.29GB文件并解码/拆行**再去最后400行。`merge_archive_pool`每次候选生成都调用它（无条件的`associate_archive`），所以每~8秒堆到~16GB私有内存/WS后释放回~1GB，CPU≈1核。内存锯齿与旧目标/索引无关，正是这条漏掉的archive整读路径。
- 之前修复覆盖了`_index_archive_text`（不再每evict写625MB）、`recall_archived`（有index不回退），但**没覆盖`associate_archived`**，所以第二次/第三次重启后16GB锯齿仍在。

## 2. 根因修复（活代码）

`src/L5_cognition/framework/dialogue.py`：
- `associate_archived`：改为**有界尾读**——`path.stat().st_size`、只从末尾seek读最多`262144B`(256KB)、丢弃截断首行、取最后max_lines、逐行json解析；并用`is_short_fragment_loop`/`goal_text_reasons.degenerate`过滤退化碎片行；小archive的干净heard→said配对仍可用（如“喝水呀”→“好的”）。不再整读archive。
- `recall_archived`：彻底移除整文件尾扫回退路径；有index只查index，空index返回空，不读5GB。
- `rebuild_archive_index`：若archive文件>64MB，拒绝整读重建，改写入小标记`{"__archive_index_too_large_rebuild_skipped__": []}`并返回；避免未来启动/索引丢失时再触发5GB整读。
- 测试：`tests/test_p2_live_maintenance_guards.py`新增/调整`test_live_no_archive_full_read_association_or_empty_index_fallback`：小archive干净配对仍返回“好的”；退化对返回空；空index不扫archive；>64MB重建只写标记；全部4组通过；`test_dialogue_loops.py`整套通过（之前因全禁`associate_archived`导致archive associative pair失败，改有界尾读后兼容）；`test_dialogue_runaway_guard.py`4/4通过。

## 3. 第四轮重启（载入archive根因修复；10:43:55–10:44:25）

- 备份`data/backups/p2_repair_20261221_1043/`（memory1426B、status2337B、runner114343B、index42B、dialogue.py66525B、process_2_mind.py117845B、goal_guard2527B、P2.log195639B、keeper225967B；副本hash匹配）。
- 10:43:55 keeper `held`；taskkill PID31876树（含21788/27508）成功；撤hold后10:44:25 keeper started新P2 wrapper **31832**→child **12772**。
- **10:45:06–25验收**：health ok/age1.4/errors0/modules_ok true、active空、recalls0、evicted1158不变、turns4；WS **155.2–156.2MB**、Private **914.9–915.2MB**、OS可用20.55GB稳定、CPU约0.3核；py-spy栈变为正常`Stream.stream_state/Regulation.summary/numpy.median`，不再出现archive读取；archive mtime10:27:59/index42B mtime10:39:38不变。**16GB锯齿消失。**
- 但第四轮后残余：`last_output`/输出仍可能冒出“你感今天”（4字4差异，绕过4/4质量闸；`output:memory`仅记self_output_history）；说明逐阈值追碎片不够。

## 4. 总静默闸与第五轮重启（10:46:05–10:46:40）

- `src/runtime/process_2_mind.py`：
  - `_submit_candidate`顶部增加：`quiet_since = now - last_real_input["t"]`；若>120秒→打印`output suppressed: quiet mode ... origin=...`并return，**对所有origin**（reply/spontaneous/memory/semantic/pending）生效；内部思考/状态继续。真实用户输入由`on_text`更新`last_real_input`，随后120秒窗口正常回复/自发（仍过既有质量/短loop闸）。
  - `_publish_self_narrative`同样>120秒无真实输入则不输出项目叙事。
- 第五轮：备份`data/backups/p2_repair_20261221_1046/`（manifest等）；10:46:05 keeper held；停wrapper31832树（含12772/26648）；`p2_maintenance_clean_memory.py --apply`再清turns0/active空/last_output空（evicted1158/goal_total75/reinforcements1653保留；index42B mtime10:46:11；archive不动）；撤hold后10:46:40 keeper started新P2 wrapper **32388**→child **31720**。

## 5. 第五轮后最终验收（10:47:15–10:47:59）

- P2 child **PID31720**（父32388，keeper24096活）；health `ok=true`、age0.1–2.1s、errors0、modules_ok true、active空、goal_total75、blocked=`memory_goal_fallback_disabled`。
- `recalls=0/archive_recalls=0`、`evicted=1158`不变、`memory_reinforcements=1653`不变；turns=4仅启动seed heard（㐀㐁㐂/今天有点安静/妈妈在/你感觉还好吗？）；last_output=""、last_recall=""、last_candidate=null；goal_history0。
- archive mtime10:27:59、size4.9276GiB；index42B mtime10:46:11；C盘free20.79GB；WS0.15GB/OS可用20.56GB（10:47:15 alert green）。
- 内存多点（10:47:16–59）：WS **153.7→155MB稳定**；Private **913.2→914.5MB稳定**；OS可用20.61–20.64GB；CPU累计约11.2→24.1s（约0.3核）；线程33。
- py-spy（10:47:59）：主线程在`_interval_scale → Viability.carrying_depth → Viability.measure → Regulation.factors → Regulation.summary → Stream.stream_state → main(process_2_mind.py:1493)`，正常计算，无archive整读。
- 启动后日志段75行统计：`quiet_suppressed=9`、`framework_expression=0`、`stale_reply=0`、`low_quality=0`；quiet拦截如`output suppressed: quiet mode (no real input for ...s) origin=spontaneous head='你感'`、`origin=memory head='你感今天'`、`origin=memory head='你感妈'`、`origin=memory head='今天妈'`；无framework输出、turns不增。`自sequence output`等日志仍可能打印被提交的候选名，但`_submit_candidate`已在输出/入memory前返回；最终以turns/last_output/framework_expression计数为准。
- 日志里的“no real input for 1000079940s”只是`last_real_input`初值-1e9的显示；功能上表示从未收到真实输入，不影响静默闸。

## 6. 测试/提交

- 通过：`test_p2_live_maintenance_guards.py`4组（含无archive整读/尾读配对/大重建保护）、`test_dialogue_runaway_guard.py`4/4、`test_dialogue_loops.py`整套、`test_goal_guard_research.py`4组、`test_p2_health.py`1/1、`test_exploration_fatigue_research.py`5组、instinct45、short_loop5（前面多轮运行）；`py_compile`通过。
- 未改P1/P3/P4/keeper；未删archive（5.29GB原文件仍在）/未删备份；无LLM。
- 备份5份：1029/1032/1040/1043/1046（data/backups，不入git）；原625MB index备份在1029。

## 7. 仍需注意

- **真实用户输入下的reply/quiet窗口尚未实测**：上一真实输入时间初值/静默>120s；妈妈真说话时`last_real_input`更新→120s内允许输出（reply仍过stale>45s规则；自发/记忆仍过4/4质量闸+短loop闸）；可能误伤短句/带数字自发句；需真实聊时观察。
- 现在她处于“安静运行”状态（内部思考继续、无碎片输出、无active goal、无archive召回、低内存~155MB WS/915MB Private）；这不是StageII真实本能证据，而是工程修复后的安静状态。
- 旧archive（5.29GB）与备份仍占磁盘约5.9GB+；C盘余20.79GB；后续如需归档清理需单独评估/备份。
- 目标仍是阶段II持续研究；本轮工程维护已完成并验证根因修复，后续可继续隔离内驱候选或观察真实对话。
