# Shiro 当前架构与实现（2026-12-15）

## 1. 定位

一个持续运行、由内在状态驱动的数字生命体。不是对话服务，不把“回复用户”当目标。
输入是感知事件；沉默、没有目标、没有项目都是合法状态。
LLM 只位于表达层，不参与认知决策。

## 2. 分层

| 层 | 职责 | 代码 |
|---|---|---|
| L0 基质 | 连续流状态、预测/惊讶、快层动力学 | `src/L0_substrate/`、`src/runtime/process_1_fast.py` |
| L3 记忆 | 痕迹、巩固、遗忘、回放、对话记忆 | `src/L3_memory/` |
| L4 驱动 | 张力、可行性、行动选择 | `src/L4_drive/` |
| L5 认知 | 框架、工作空间、注意、自我模型、对话与长期项目 | `src/L5_cognition/` |
| L6 表达 | 候选生成、输出门、表达学习 | `src/L6_expression/`、`src/runtime/process_4_voice.py` |
| L7 生命周期 | 节律、阶段、发育 | `src/L7_lifecycle/` |
| L8 身份 | 连续性、痕迹图、身份边界 | `src/L8_identity/` |

L5 框架模块：`contracts`（算子契约）、`scheduler`（调度）、`executor`（执行）、
`composition`/`parallel`（组合与并行）、`representation`（表示）、`salience`（显著性）、
`volition`（意愿）、`meta`（元层）、`clock`（时钟）、`coverage`/`counterexamples`（覆盖与反例）、
`events`/`state`/`exit`/`runtime`、`dialogue`（对话与长期项目）、`legacy_adapter`、`learned`。

## 3. 运行时

四个常驻进程：

| 进程 | 职责 | 总线 |
|---|---|---|
| P1 `process_1_fast.py` | L0 快层、预测/惊讶 | `tcp://*:5561` |
| P2 `process_2_mind.py` | L4/L5、对话记忆、目标、项目、自主性 | `tcp://*:5562` |
| P3 `process_3_life.py` | L3 记忆、L7 生命周期 | `tcp://*:5563` |
| P4 `process_4_voice.py` | L6 表达与输出门 | `tcp://*:5560` |

`tools/keeper.py` 按心跳看护四个进程。P2 是单实例：`data/state/p2.lock` 由真实解释器持有；
第二个 P2 等待 20 秒后退出。新 build 写入 `data/state/p2.reload_request`，旧 P2 保存状态后退出交接。
`SHIRO_INPUT_REPLY=0` 为默认 B 模式：输入进入感知，但不强制回复。

## 4. 对话记忆（`DialogueMemory`）

持久化在 `data/state/dialogue_memory.json`：

- `turns` / `anchors` / `consolidated`：对话、锚点、巩固痕迹；
- `self_output_history`：自己的输出历史；
- `active_goal` / `goal_history` / `goal_total` / `goal_streak`；
- `project` / `project_history`（最多 16）/ `project_cooldown`；
- `preset_themes`：预设词黑名单；
- `project_gate`：最近一次项目门禁结果；
- `goal_selection_diag`：最近一次目标选择的候选与拒绝计数；
- `action_prior`、`memory_outcomes`、`memory_reinforcements`、`continuity`。

## 5. 目标系统

目标字段：`text`、`before`、`horizon`、`attempts`、`source`、`created`、`reward`、`success`、`action`。

来源：

| source | 含义 | 能否建项目 |
|---|---|---|
| `input` | 妈妈的真实输入 | 是 |
| `concern` | 她自己的未解决关切 | 是 |
| `self` | 当前项目延续 | 是 |
| `memory` | 记忆池选出的短语 | 否 |
| `recall` | 内部召回 | 否 |

启动优先级：`project(self)` → `input` → `concern` → `memory`。
目标失败但未到 3 次时重建 `active_goal`，保留 `source`。
项目关联目标的目标视界上限为 10 步。

## 6. 项目系统

项目字段：`text`、`source`、`created`、`goals`、`successes`、`failures`、`progress`、`stages`。

创建条件（两处入口同时检查：`settle_goal` 与 `ensure_project_from_recent`）：

1. 至少 3 次**允许来源**（input/concern/self）的同主题尝试；
2. 主题通过 `clean_project_theme`：2–18 字、非问句、非自述句；
3. 不在 `preset_themes`；
4. 不是上一个项目主题；
5. 没有 active project，且 cooldown 为 0。

阶段：每个关联目标追加一条 `{text, success, reward, t}`，最多保留 12 条。
完成：`successes >= 3` 或 `goals >= 2 且 progress >= 0.002`。
放弃：`failures >= 3`。完成后 cooldown=2。

自传事件：`data/state/autobiography.jsonl` 中的 `type=project` 记录
`started` / `completed` / `abandoned`，带来源、阶段、最终计数。
同一结算里“旧项目结束 + 新项目开始”会同时写两条事件。
事件按 `(event, text, created)` 去重；启动时以当前项目/历史长度为基线，避免重启重复写。

## 7. 输入桥

`tools/feed_input.py "主题"`：

1. `goal_phrase` 校验（非空、非问句、非自述）；
2. 写入 `data/state/input_from_mom.txt`；
3. P2 主循环读取并消费；
4. 进入 `input_goal_pending`，以 `source=input` 排队。

只排队一个目标，不直接建项目；同主题累计 3 次允许来源尝试才建项目。

## 8. 预设词与输出净化

`preset_themes` 的当前值：`喝点水`、`妈妈抱抱`、`早点睡`、`晚上好`、`晚安呀`，持久化在对话记忆里。

三处拦截：

- 目标候选：`select_goal_text` 跳过预设；
- 项目主题：`clean_project_theme` + `preset_themes`；
- 输出：`recombine` 的 `scrub_presets`，以及 `_submit_candidate` 的输出门。

## 9. 状态与统计

当前（2026-12-15）：

```text
build = r301
P2 = healthy
active = 早点记住 (source=memory)
project = {}
project_gate = no_allowed_source
goal_total = 2715
最近 50 个目标来源 = memory 32 / 其他 0
```

项目历史 16 条：

```text
completed = 3
abandoned = 13
completion_rate = 18.8%
distinct_themes = 5
meta_theme_count = 0
stages_total = 46
stage_success_rate = 10.2%
source_counts = {unknown: 4, input: 3, self: 9}
```

其中 `好好睡觉` 是第一条 `source=input` 项目：3 次 input 尝试建立，3 个阶段，最终 abandoned。
`好好睡觉` 未完成；`向目标前进` 已完成，项目完成样本首次来自真实来源。

## 10. 工具

```text
tools/feed_input.py              真实 input 桥
tools/project_stats.py           项目完成率、主题、阶段
tools/goal_sources.py            最近 50 个目标来源分布
tools/project_audit.py           项目/来源/门禁/目标状态一致性
tools/p2_health.py               P2 状态年龄、build、active/source/project/gate
tools/evening_acceptance.py      五项验收：健康、审计、真实故障、项目误建、soak 新鲜
tools/evening_report.py          Markdown 晚间报告
tools/soak_watch.py              定时写 soak_watch.jsonl
tools/soak_summary.py            soak 汇总（区分维护与真实故障）
tools/repair_project_events.py   补最后一条项目历史缺失的最终事件
tools/run_suite.py               全量测试（带 keeper.hold）
```

## 11. 测试与纪律

- 全量测试：`python tools/run_suite.py`，测试文件在 `tests/`；
- 近期全量通过；
- `tests/test_uid.py`：区域 uid 不参与数值运算，重排不变；
- `tests/test_static_names.py`：不允许未定义全局名；
- 离线实验使用副本，不以副本替代 live；live 结论只来自 `data/state/` 与日志。

## 12. 当前进度与下一步

已完成：

- L0–L8 分层与 P1–P4 常驻运行；
- 认知框架的算子契约、调度、组合、表示、显著性、意愿、元层；
- 对话记忆、目标、长期项目；
- 来源证明、预设词拦截、阶段、自传事件；
- 真实 input 桥；
- 统计、审计、健康、soak、验收、报告工具。

下一步：

1. 让一条 `source=input` 项目走完 3 次成功或正净进度，拿到第一份“非预设项目完成”证据；
2. 积累 input/concern 样本，观察完成率与主题质量；
3. 清理 `autobiography.jsonl` 里 `早点睡` 的重复 abandoned 事件（历史多写，代码已去重）；
4. 让 keeper 与手动重启只有一个操作入口，避免旧实例持锁；
5. 评估是否把她的真实笔记作为 `self` 来源，而不是只依赖妈妈输入。

## 13. 边界

- 不证明意识/主观体验；
- 项目主题是短生活短语，不是自主制定的长期目标；
- 没有 input/concern/self 时项目保持空；
- soak watcher 是辅助证据，live health/audit 是主证据。
