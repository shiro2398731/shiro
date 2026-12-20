# 阶段II·第69轮 S2-68：索引写节流候选补丁草样（隔离测试；未接入活DialogueMemory/P2）

> **候选研究，不接活P2/未改`dialogue.py`/未重启/未改archive**；无LLM。接S2-67热点：`_index_archive_text`每次evict同步`json.dumps`+`write_text`整个625MB `archive_index`。本模块提供可评审的替代实现，但实际活体修复仍需妈妈授权+备份+维护窗口。

## 候选文件

- `src/L5_cognition/dialogue_index_policy_research.py`：`ThrottledArchiveIndexMemory(DialogueMemory)`
  - 构造参数新增`flush_every=5`、`index_text_max_chars=512`；
  - 重写 `_index_archive_text(text)`：token索引更新只在内存做，**仅置dirty并计数**；不直接写文件；
  - `flush_index(force=False)`：只有dirty且（`_evictions_since_flush >= flush_every` 或 force）才落盘，之后计数清零；
  - `save(path)`：先`flush_index(force=True)`再`super().save(path)`（降低正常退出丢索引风险）；
  - 索引row文本截断到`index_text_max_chars`，防止旧长复读文本（可能让index到625MB）继续进入索引；archive的整条旧turn仍由继承的`_append`原样写入（证据/归档不丢）。
- **未修改`src/L5_cognition/framework/dialogue.py`、未接P2、无live import**（静态检查见下）；仅是候选子类，供未来评审/测试。

## 隔离测试（临时目录；3组全过）

`tests/test_dialogue_index_policy_research.py`：
1. `capacity=3, flush_every=5, textmax=32`，`_append`13次→`evicted=10`；`index_write_count==2`（只在第5/10次evict落盘），索引JSON有效；archive有10行完整；额外1次evict→dirty未写，`flush_index(force=True)`写1次，再force不重复写。
2. `capacity=2, flush_every=5, textmax=16`：长文本`很长的旧复读*200`被evict后，index所有字符串长度≤16（截断），archive仍含完整long_text；旧短文本也保留。
3. `DialogueMemory is not ThrottledArchiveIndexMemory`、`not issubclass(DialogueMemory, ThrottledArchiveIndexMemory)`，原活类未被替换。
- 现有测试：`test_instinct_research.py` 45组、`test_short_loop_research.py` 5组全过。

## 预期作用/边界（待验证，不夸大）

- 若未来授权并正确接入：每evict不再全量序列化/写625MB索引，写频次降为1/5（可调），应能显著降低该路径的内存尖峰/IO；索引文本值上限可阻止继续膨胀。
- **不等于解决**：
  - 未解决旧memory/archive召回循环（active_goal=记住我们的约定/source memory、recalls209/archive_recalls209/reinforcements1243、last_recall旧碎片）；仍需查/停该回路，否则旧碎片继续输出/淘汰。
  - 未自动迁移现有625MB索引/5.29GB archive；旧索引值可能仍含巨大长文本；要加载/迁移需备份、可能产生一次大内存/IO，需维护窗口/离线工具，不建议直接在线加载。
  - 延迟落盘有崩溃丢最近≤4次evict索引更新的窗口；索引可以从archive重建，但rebuild会读5GB，需先解决archive规模；正常save会强制flush，但P2是否按该路径调用save需检查。
  - `index_text_max_chars=512`会截断长文本，可能影响从archive索引抽长句召回（但archive本身保留完整；且当前碎片召回本身是问题）；需人工评审接受代价。
  - 该子类只研究/临时测试；未集成P2/keeper/真实对话流程，**不能直接拿去替换活DialogueMemory**。

## 若要接活体：授权后建议顺序（不执行）

1. 先读/评审候选子类与测试，确认与line250 `_index_archive_text`/line997 `_append`/line1414 rebuild的兼容性；补充更多测试（异常写失败/并发/崩溃恢复/序列化等价/大小上限）。
2. 备份关键state（已有轻量快照`data/experiments/p2_watch_backup_20261221_002831/`；完整备份archive/index需规划磁盘21GB）。
3. 维护窗口：确认keeper.hold/受控重启流程；用离线脚本迁移/缩小索引前先备份；不直接rebuild 5GB；灰度/只读观察写次数、WS、evicted、health、last_output。
4. 同时处理旧memory循环/archive清理方案；未授权不kill/不删archive/不rebuild/不接活。

## 能说明/不能说明

**能说明**：候选子类在临时目录测试中把每evict写盘降为每5evict一次、索引文本截断、archive原样保留；未修改活类/未接P2；测试全部通过。给出一个具体可评审的修复方向。
**不能说明**：未在实际P2验证、未证明会解决WS尖峰（仍需profile/授权灰度）；不代表旧memory循环/5GB archive/625MB索引已处理；不是Stage II证据；未改任何活文件/无LLM。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_dialogue_index_policy_research.py   # 3组全过
.\.venv\Scripts\python.exe tests\test_instinct_research.py              # 45组
.\.venv\Scripts\python.exe tests\test_short_loop_research.py            # 5组
```
