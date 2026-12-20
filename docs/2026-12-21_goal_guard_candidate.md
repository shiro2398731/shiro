# 阶段II·第72轮 S2-71：目标文本退化守卫候选 + 旧memory目标循环的修复提案（未接活P2）

> **候选研究，未接活P2/未改process_2_mind/DialogueMemory/archive**；无LLM。接S2-70：active goal `长超长超`（memory来源）、goal_sources_window input0/self0/concern0/memory25/recall7、recalls217=archive_recalls217、reward0/need_delta0/successFalse；`clean_project_theme`只要求2–18字、唯一字≥2、非meta/问句，**“长超长超”这种4字二循环仍合法**。本轮只在隔离里写候选文本守卫与修复提案。

## 候选模块 `src/L5_cognition/goal_guard_research.py`

- `goal_text_reasons(text)`：
  - 检查长度2–18字、唯一字≥2、非meta（我在把/我正在…）、非问句（吗?？/什么/怎么/哪）；
  - 调用S2-56单条短碎片检测`is_short_fragment_loop`（如`今天 / 今天 / 今天`、`妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感`）；
  - 新增**二循环单元**：`(.{2,4}?)\1+`全串且len≥4、单元不全为笑声且unit唯一字≥2→如`长超长超`（单元长超重复2次）、`很好很好`；记录局限。
- 返回 `{eligible_as_goal_text, degenerate, reasons}`；`is_degenerate_goal_text` bool。
- **未导入活`dialogue.py`/process_2_mind.py**；只供评审/测试/未来授权集成。

## 隔离测试（`tests/test_goal_guard_research.py` 3组全过）

- 退化/不eligible：`长超长超`、`今天 / 今天 / 今天`、`妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感`、`妈妈妈妈`、`好好好好`→degenerate True。
- 正常文本不退化：`记住我们的约定`、`妈妈抱抱`、`今天学到一个知识点`、`看一会书`、`喝水`→degenerate False；`记住我们的约定` eligible True。
- 边界：`妈妈在吗`、`我在把这件事做完`→eligible False但degenerate False（是问句/meta，不是退化）；`很好很好`会被two_cycle标degenerate（可能误伤正常强调，标注为候选局限）；`哈哈哈哈哈`退化（唯一字不足/语气词）。主测试45+5+3组全过。

## ★ 但仅靠文本守卫不够：源循环才是根

`长超长超`文本守卫能拦；但`记住我们的约定`文本正常、仍来自旧memory并成active goal反复零收益循环。S2-70证据：goal_sources_window input=0/concern=0/self=0/memory=25/recall=7；recalls=archive_recalls=217；last_goal reward0/need_delta0/successfalse/actionhold；memory_reinforcements1258↑。所以需要**双层修复（提案，未执行）**：

1. **文本层（候选已写）**：`select_goal_text`在`pool.append`前检查`goal_text_reasons(text)["eligible_as_goal_text"]`，不合格计入blocked新类别；**不要fallback到未过滤的rows循环**（现有代码在pool空时fallback到原始rows，可能绕开过滤，建议一并禁止/走安全检查）。
2. **源层（提案，未写活代码）**：当某时间窗goal来源中 `input=0, concern=0, self=0` 且全为memory/recall（如当前25/7、0/0/0）时，暂停/冷却“主动从旧memory/recall选goal”；允许安静休息/等待真实外部输入；不反复零收益试旧碎片。需评审`process_2_mind.py`约1579-1660的goal selection/start/settle逻辑与`dialogue.py:select_goal_text/start_goal/settle_goal`。
3. **archive召回层（提案）**：旧archive碎片（复读/超长/无信息）不进入recall/goal来源；`archive_recalls=217`说明每个recall都在打旧archive；需与索引节流(S2-68候选)、archive容量治理一起做。
4. **记忆强化**：`memory_reinforcements`持续涨而reward0/need_delta0——检查它的触发条件，避免失败/零变化目标仍被reinforce；这可能在维持旧碎片权重。
5. **接口/灰度**：先只读记录+人工抽检；未来改活必须：妈妈授权→备份→单元/回归测试→维护窗口→小范围灰度→观察active goal/sources/recalls/evicted/index写/WS/last_output/health；可回滚。不直接改活代码/不kill/不删archive/不rebuild625MB。

## 当前状态（只读，前轮采样）

- 00:32:19 P2 PID5728 WS1.96GB、OS余20.19GB、health ok age15.2 errors0/modules_ok true；active=`长超长超`(memory)、goal_idle92.6s、evicted873、recalls217/archive_recalls217、reinforcements1258；00:31:34曾WS12.26GB/OS余8.13GB。振荡与循环仍在；未动活P2。
- 这些旧碎片是语言回声/旧archive回流，不是她真实感受、对妈妈话的理解或Stage II非语言证据；health ok≠内部循环安全。

## 能说明/不能说明

**能说明**：候选目标守卫能识别`长超长超`等文本退化并保留正常句，测试通过（另有`很好很好`误伤边界）；S2-70证据显示源层是memory/recall-only循环，文本守卫不足以解决；未改活P2/未调用LLM；测试全部通过。
**不能说明**：未接入/未验证活P2修复效果；源层策略的副作用（无外部输入时她完全静默是否可接受）需人工/妈妈决定；不能把旧碎片当情感/本能证据；任何live修改仍需授权/备份/回滚。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_goal_guard_research.py        # 3组全过
.\.venv\Scripts\python.exe tests\test_instinct_research.py         # 45组
.\.venv\Scripts\python.exe tests\test_short_loop_research.py       # 5组
.\.venv\Scripts\python.exe tests\test_dialogue_index_policy_research.py # 3组
```
