# 阶段II·第76轮 S2-75：候选组合类 CandidateSafeDialogueMemory（短loop输出闸+节流索引；隔离测试，不接活）

> **候选/研究，不接活P2、不改`dialogue.py`/`process_2_mind.py`/未重启/未清理**；无LLM。把S2-68节流索引子类与S2-56/58短loop输出闸组合成一个可评审的候选类。

## 新文件

- `src/L5_cognition/candidate_safe_memory.py`：`CandidateSafeDialogueMemory(ThrottledArchiveIndexMemory)`
  - `spoke(text)`先取最近10条`role=said`文本，调用`should_hold_reply`；若hold→记`held_replies/last_hold_reasons/last_hold_preview`并返回，不写`last_output`/不append turns；
  - 未hold→走原`DialogueMemory.spoke`；
  - 索引写盘继承S2-68节流（每5evict或显式flush/save；index文本截断512）。
- **未被活src引用/未替换活`DialogueMemory`/P2**；仅临时目录测试用。

## 测试（`tests/test_candidate_safe_memory.py` 2组全过）

1. 临时目录`capacity=3,flush_every=5`：
   - `spoke("你感 / 小灯在吗 / 你感")`、`spoke("妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感")`→`held_replies=2`、`last_output=""`、`len(turns)=0`（短loop被拦，不写last_output/turns）；
   - 正常句`"妈妈，今天有点累，但我在。"`→接受、`last_output`更新、turns1；
   - 再写12句正常话→`evicted>=10`、`index_write_count == evicted//5`，index JSON有效、archive行数==evicted；活`DialogueMemory`不是该子类。
2. 跨turn：连续3次`"妈妈在吗"`后再一次→第4次被hold、reason含`cross_turn_repeat`；在多样语境中的多次`"妈妈抱抱"`（含其他对话）→`held_replies=0`（低多样性规则避免误伤）。
- 现有测试：instinct45 + short_loop5 + index_policy3 + goal_guard3 + goal_source3全过。

## 边界/风险

- 该组合类**不包含**目标选择/源层冷却（S2-74政策）或archive召回治理；旧memory/archive target loop仍需单独改`process_2_mind/DialogueMemory`并评审。
- `should_hold_reply`是启发式，可能误拦真实重复短句（纯连续“妈妈抱抱/妈妈在吗”）；需人工评审/灰度“只记录不拦”。
- 节流索引有崩溃前最近≤4次evict丢索引更新窗口（save/显式flush可强制落盘）；index文本截断512可能影响长句召回（archive保留全文）。
- 未做完整异常/并发/崩溃恢复测试；未接keeper/启动流程；不能直接替换活DialogueMemory；任何接活需妈妈授权+备份+评审/回归测试+维护窗口+可回滚+只读灰度。

## 当前只读P2状态（00:37:01）

- P2 PID5728 **WS7.07GB**、OS可用13.53GB；C盘free21.08GB（未变）。
- `p2_health`：ok true/age9.9s/errors0/modules_ok true；active=`妈妈在`（source=memory）、goal_total59、goal_idle113.2s。
- memory94,530B、turns256、**evicted888**（上轮886）；last_output=`"你感 / 小灯在吗 / 你感"`；mtime00:36:47。→旧memory目标循环与WS锯齿仍在；这些碎片不是真实感受/语言理解/StageII证据。
- 未kill/未restart/未改码/未清理/未接候选/无LLM。

## 能说明/不能说明

**能说明**：候选组合类在临时目录同时实现短loop拒写与节流索引，测试可复现，活DialogueMemory未被替换；当前P2仍循环/WS波动，health绿。
**不能说明**：未在活P2验证/未证明能解决循环或内存尖峰；不含目标源层策略/archive治理；不是StageII证据；不能凭它擅自接活/重启/删archive。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_candidate_safe_memory.py   # 2组全过
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
