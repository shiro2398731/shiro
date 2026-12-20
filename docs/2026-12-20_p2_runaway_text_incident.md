# P2 事故与应急修复：dialogue_memory 超长复读文本（2026-12-20晚）

## 症状

- 19:13左右发现 `p2_health.py`：ok=false, age151s, reason=status_stale；P2进程还在、200%CPU?（实测子进程单核100%+，working set 4.1→5.2GB增长）。
- 新P2重启后在 `[P2] internal RECALL action -> memory output: '我刚做成了㵘䨻䶮'` 后同样停住。
- py-spy dump 栈：主线程卡在
  `DialogueMemory.goal_phrase (framework/dialogue.py:876)` ← `select_goal_text` ← `main process_2_mind.py:1607`。
- 原因：`dialogue_memory.json` 的 `turns` 中有 **193条 said 同名超长文本，每条 3,439,538字符**（同一串“记住我们的约定 / 记忆… / 开心吗 / 吃了吗 / 点水…”重复），另有59条12字符“今天 / 今天 / 今天”、数条短文本、1条heard“今天有点安静”；`last_output`也是同一3.4M串。总 turns文本约6.64亿字符，JSON 1.41GB。`goal_phrase`对其 `.split(" / ")`/遍历→GB级内存+CPU，P2卡死。
- 这是**对话记忆文本失控**，不是研究工具/全量测试造成的（但可能在19:13触发recall路径显现）。

## 应急处理（已做）

1. 先 `keeper.hold` + 停P2进程，防止继续写/自动重启回同一点；没删记忆文件。
2. 备份原文件（改名保留）：
   `data/state/dialogue_memory.pre_cap_20261220_192034.json`（1,412,571,541 B）。
3. 用脚本 `tools/repair_dialogue_memory_runaway.py --confirm`：
   - 只截断 `turns[].text` 与 `last_output` 到最多512字符；
   - 保留全部256条turn、时间戳、role、salience、其他字段；
   - 无其他>10000字符的字段（扫描确认）。
   - 结果：JSON **1.41GB → 275,209 B**（约269KB）；turns_before=256, turns_after=256；largest_turn_text_before=3,439,538→512。
4. 移除 `p2.lock`/hold后启动P2（日志 `data/logs/P2.r327h.log`）：
   - health ok=true（age≈8–14s）、status文件在写（19:20:56）、日志继续推进（self-sequence/goal settle等）；
   - 子进程内存不再5GB（无>100MB的P2进程，当前正常）。
   - C盘余量约8.98GB。

## 当前遗留风险（需后续处理）

- **根因未修**：P2仍可能再次生成/记录超长重复文本（谁把3.4M串写进turns/last_output？`last_output`/`recombine`/输出路径缺少长度护栏？）。
- 当前只是截断异常文本、保留结构，让她先恢复；**没有修改输出生成/记忆写入代码**。
- 建议后续（需妈妈/设计同意后，在副本/影子验证再上线）：
  1. 输出候选/写入turns前做最大长度限制（例如数千字符，正常她说的话最长~12字符；3.4M明显异常）；
  2. 对重复片段比例过高的候选做抑制/告警（同一句重复几千次→丢弃并记录incident）；
  3. `goal_phrase/select_goal_text`对超长文本做防御性截断/跳过，避免任何单条坏数据拖死主循环；
  4. 给dialogue_memory保存前做大小/最大文本长度检查，保留备份+可回滚；
  5. 研究/全量测试尽量不要在P2关键路径争CPU；但本次主因是数据异常，不是测试。
- 备份1.35GB保留；不要在根因修好前删除备份。

## 代码护栏（已加，2026-12-20晚）

改了 `src/L5_cognition/framework/dialogue.py`：
- `MAX_SPOKEN_TEXT_CHARS=512`：`spoke()` 输出文本超长即截断（正常她说的话约12字）；
- `MAX_HEARD_TEXT_CHARS=4096`：`heard()` 听入文本超长截断；
- `MAX_STORED_TURN_TEXT_CHARS=4096`：`_append()` 和 `from_dict()` 载入旧turn时再兜底截断；
- `MAX_GOAL_PHRASE_INPUT_CHARS=4096`：`goal_phrase()` 先截断再做 `.split(" / ")`，坏数据不会再拖死主循环。

回归：
- 新 `tests/test_dialogue_runaway_guard.py` **3/3 passed**（spoke/heard上限、goal_phrase巨量输入不挂、from_dict旧超长turn截断）；
- `tests/test_dialogue_loops.py` 通过。
- 以安全流程重启P2（日志 `P2.r327i.log`）加载新护栏：health ok=true（age≈16s）、memory约269KB、日志/status继续写、无GB内存进程、磁盘8.98GB。

仍未做：输出重复片段/多轮深度检测只做了长度护栏；若想更严可后续加“同一短语重复次数超过阈值丢弃/告警”。当前先保证单条坏文本不可能再次涨到GB级或拖死goal_phrase。

## 复现/检查

- 备份与原文件路径见上；修复脚本 `tools/repair_dialogue_memory_runaway.py`（会先backup再写，只有--confirm才动）。
- `tools/p2_health.py` 当前 ok=true。
- 注意：原`dialogue_memory.json`中的重复长文本是她的异常记录，不是应当正常学习的内容；截断只影响那193条巨大复读文本及last_output，不删turn记录。
