# 阶段II·第55轮 S2-54：对话归档只读取证（不删、不rebuild；只读）

> 只读调查上轮发现的5.29GB `dialogue_archive.jsonl`；不改/不删、不调用`rebuild_archive_index`、不动活P2。工具 `tools/stage_ii_archive_forensics.py`；JSON `data/experiments/stage_ii_archive_forensics.json`。

## 代码路径（只读）

- `src/L5_cognition/framework/dialogue.py:_append`：当`turns`达到`capacity`时，按salience最低淘汰旧turn；若`archive_path`配置，**把被淘汰的old turn以jsonl追加到archive**，并`_index_archive_text`写`archive_index`（在live、无suite.lock时）。
- `rebuild_archive_index()`：`path.read_text().splitlines()`读整份archive、重建每token最近8条文本，然后写`archive_index_path`。对5.29GB archive=大IO/内存风险，**不能随意调用**（会写625MB索引）。
- `src/runtime/process_2_mind.py:441-442/574-575`：活P2也配置这两个archive路径并加载DialogueMemory。
- 当前`DialogueMemory` cap之前修复/护栏只保证新复读候选不被spoke，**archive里已有旧污染不会自动清**。

## 取证结果（本次快照）

- `dialogue_archive.jsonl`：存在，**5,290,915,356 bytes（约5.29GB）**；3秒间大小不变（delta=0）；尾部4行全是旧复读：
  - 文本预览都是 `"妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`，role=said，provenance有output:spontaneous/reply，时间戳2026-12-20T15:49–15:51 UTC（本地23:49–23:51）；不是本次取证新写。
- `dialogue_archive_index.json`：存在，**655,283,297 bytes（约625MB）**；索引未加载/未重建。
- 当前`data/state/dialogue_memory.json`：**93,862 bytes**，turns **256**，evicted **824**，last_output=`"你感 / 小灯在吗 / 你感"`，last_heard=`"你感觉还好吗？"`；说明当前memory体量正常（修复后~90KB级），但last_output仍是旧的短碎片（不是完整回答）。
- 未读/未改其他大文件；未调用rebuild；无LLM/无语言生成；活P2未被本工具触碰（只读取文件stat/尾部）。

## 判断

1. **archive不是普通日志，是DialogueMemory淘汰turns的jsonl历史沉淀**；5.29GB里是大量旧复读碎片，且索引625MB与它配对。当前3秒不增长，可能是因为护栏后不再产生复读候选/不再大量淘汰，但历史污染仍在，占用磁盘大头。
2. **不能直接删/直接rebuild**：可能有程序/审计/记忆召回依赖；rebuild会读全5GB并覆盖索引，风险大。先备份、确认无进程写、再在授权窗口内决定保留/归档/压缩/截断与索引重建方案。
3. 当前memory仍显示last_output碎片，说明过去复读污染没从live memory完全消失；但`last_heard='你感觉还好吗？'`是老输入，不代表她当前理解/回答。继续区分“语言碎片”与真实非语言行为证据：不能把这类archive碎片当她的想法/情感，也不能用它们证明Stage II。

## 建议（待妈妈授权；本轮不执行）

- 只读确认哪些进程/工具还会打开archive/index；是否有活跃P2/P4写入；检查磁盘余量。
- 授权后先做只读备份/校验，再考虑：移动旧archive到冷备份/压缩、重建小索引（或禁用archive/限制容量/轮转）、清理旧P4.log/utterances（另做依赖检查）；不删事故备份前确认证据需求。
- 长期：在DialogueMemory里加archive容量/轮转/去重护栏（需单独代码评审+测试+授权）；现在只是指出风险，不改活体。

## 能说明/不能说明

**能说明**：archive5.29GB、index625MB、当前memory93.9KB/256turns/824evicted、尾部旧复读且3秒不增长；代码显示archive由evicted turns追加且rebuild读全archive；活P2相关路径存在。以上均只读。
**不能说明**：不能证明archive永远安全可删、不能确认是否有其他进程最近读/写；未做完整行数/去重统计（避免读5GB）；L2/影子和活P2证据边界不变。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_archive_forensics.py
```
结果JSON：`data/experiments/stage_ii_archive_forensics.json`（不入git）。
