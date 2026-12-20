# 阶段II·第74轮 S2-73：目标守卫在当前真实memory副本上的只读干跑——只挡3/180，源层必须一起改

> 只读载入`dialogue_memory.json`副本到DialogueMemory（不加载archive/index、不写活、不选goal）；无LLM。工具 `tools/stage_ii_goal_guard_dryrun.py`；JSON `data/experiments/stage_ii_goal_guard_dryrun.json`。

## 干跑结果（真实当前memory副本）

- `turns=256`、`anchors=1`、`consolidated=64`、`goal_source_rows=321`。
- 按原`clean_project_theme`/goal_phrase规则得到 **180个文本候选**；应用候选`goal_text_reasons`后：
  - **只拦3个**：`超长超长`、`长超长超`、`咕噜咕噜`（都是two_cycle_unit），其余 **177个仍eligible**。
  - 6个唯一合格文本样例：`今天有点安静`、`今天气`、`你感`、`妈妈在`、`我有点睡`、`记住我们的约定`——其中仍有`你感`、`今天气`、`妈妈在`这种旧碎片/短句；单靠文本守卫不能阻止旧memory目标循环。
- `长超长超`来源：`role="trace"`（consolidated记忆），原始预览`"你感 / 长超长超 / 你感"`；`超长超长`来自trace`"你感 / 你感 / 超长超长"`。→旧archive/consolidated碎片被召回后进入goal来源池，不是普通对话turn；需源层/召回层过滤+冷却，不是只改goal文本校验。

## 读写边界

- 干跑只读：只读live memory复制成内存对象；未改live/archive/index；未选goal/未写status；无LLM。
- 当前状态（00:35:19只读资源观察）：P2 PID5728 WS **7.65GB**、OS余13.14GB；health ok/age2.2/errors0/modules_ok true；**active goal已变成`妈妈在`**（source=memory、goal_total59、goal_idle19.2s；上一分钟是`长超长超`）——旧memory碎片还在轮流成为active goal；health绿≠循环安全。C盘free21.08GB。此前WS峰值14.23GB/free6.31GB（S2-63）。

## 结论/修复方向（只读+候选，未接活）

1. **文本守卫是必要但不充分**：能拦`长超长超`等退化片段（3个）；但`妈妈在/你感/今天气/记住我们的约定`等旧碎片仍过文本规则。
2. **源层必须改（待妈妈授权/评审）**：当`goal_sources_window`没有input/concern/self来源（当前全是memory/recall）时，不应反复从旧memory/archive/consolidated选主动goal；应有冷却/休息/等待真实输入；`recalls==archive_recalls`的旧archive召回不应直接变goal种子。
3. **召回/记忆层**：旧archive/consolidated碎片应被短loop/年龄/来源/去重过滤，不进入goal来源池；`memory_reinforcements`在reward0/need_delta0时是否应继续强化需检查；archive/index容量/节流治理（S2-68候选）。
4. **候选文本规则可再加严**（如goal至少4字且唯一字≥3、禁止只是旧碎片/短句；`我有点睡`等仍可能pass）但会误伤正常短目标（如“看会书”3字），需人工评审；源层优先级更高。
5. 接活前：妈妈明确授权→备份→回归/异常测试→维护窗口（确认keeper.hold/受控重启）→只读灰度观察active/sources/recalls/evicted/WS/last_output→可回滚；**不擅kill/不删5GB/不rebuild625MB/不改goal/不接guard**。

## 能说明/不能说明

**能说明**：真实memory副本只读干跑只拦3/180候选；当前活跃goal在`长超长超`/`妈妈在`之间换（都memory来源）；WS仍高位；旧trace/consolidated是碎片来源；单文本守卫不足。未动活P2/无LLM。
**不能说明**：未改活代码/未验证修复后效果；不能仅凭干跑断言全部成因；旧碎片不是真实感受/语言理解/StageII证据；health ok不代表内部循环安全；维护/修改/清理需妈妈授权。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_goal_guard_dryrun.py
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
