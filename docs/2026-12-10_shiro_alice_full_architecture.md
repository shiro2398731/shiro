# Shiro 全系统实现

> 当前实现说明。只描述现在的结构、分层、接口与状态。

## 系统目标

持续运行的数字生命体：L0–L8 的动力学承担思考，LLM 只在表达层翻译。
外部输入是感知事件，不强制回复；沉默与空项目都是合法状态。

## 分层

| 层 | 实现 | 职责 |
|---|---|---|
| L0 | `src/L0_substrate/` | 连续流、预测/惊讶、快层动力学 |
| L3 | `src/L3_memory/` | 痕迹、巩固、遗忘、回放 |
| L4 | `src/L4_drive/` | 张力、可行性、行动选择 |
| L5 | `src/L5_cognition/` | 框架、工作空间、注意、自我、对话/目标/项目 |
| L6 | `src/L6_expression/` | 候选、输出门、表达学习 |
| L7 | `src/L7_lifecycle/` | 节律、阶段、发育 |
| L8 | `src/L8_identity/` | 连续性、痕迹图、身份 |

L5 框架模块：`contracts`、`scheduler`、`executor`、`composition`、`parallel`、
`representation`、`salience`、`volition`、`meta`、`clock`、`coverage`、
`counterexamples`、`events`、`state`、`exit`、`runtime`、`dialogue`、`legacy_adapter`。

## 运行时

| 进程 | 入口 | 职责 | 总线 |
|---|---|---|---|
| P1 | `process_1_fast.py` | L0 | 5561 |
| P2 | `process_2_mind.py` | L4/L5、对话、目标、项目、自主性 | 5562 |
| P3 | `process_3_life.py` | L3/L7 | 5563 |
| P4 | `process_4_voice.py` | L6 输出 | 5560 |

`tools/keeper.py` 看护四进程。P2 单实例锁 `data/state/p2.lock`；
新 build 写 `data/state/p2.reload_request`，旧 P2 保存后退出交接。
默认 `SHIRO_INPUT_REPLY=0`。

## 心智对象

`DialogueMemory`：

```text
turns / anchors / consolidated / self_output_history
active_goal / goal_history / goal_total / goal_streak
project / project_history / project_cooldown / project_gate
preset_themes / goal_selection_diag / memory_reinforcements
action_prior / memory_outcomes / continuity
```

## 目标与项目

来源：`input / concern / self` 可建项目；`memory / recall` 不可。
优先级：`project(self) → input → concern → memory`。
项目创建需要 3 次允许来源尝试、主题干净、非预设、非上一项目主题。
项目阶段最多 12 条；完成 = 3 次成功或 2 个目标且净进度 ≥ 0.002；
放弃 = 3 次失败；cooldown=2。
自传事件：started / completed / abandoned，按 `(event,text,created)` 去重。

## 输入桥

`tools/feed_input.py "主题"` → `data/state/input_from_mom.txt` → P2 消费 →
`source=input` 目标排队。只排一个，不直接建项目。

## 预设与净化

`preset_themes` 持久化：`喝点水 / 妈妈抱抱 / 早点睡 / 晚上好 / 晚安呀`。
目标候选、项目主题、输出候选三处过滤。

## 状态

```text
build = r301
P2 = healthy
active = 早点记住 (memory)
project = {}
gate = no_allowed_source
项目历史 16：完成 3 / 放弃 13 / 18.8%
主题 10，旧自述污染 0
阶段 49，成功率 10.2%
来源 unknown 4 / input 3 / self 9
```

真实 input 项目：`好好睡觉`，3 阶段，abandoned。

## 工具

`project_stats`、`goal_sources`、`project_audit`、`p2_health`、
`evening_acceptance`、`evening_report`、`soak_watch`、`soak_summary`、
`repair_project_events`、`feed_input`、`run_suite`。

## 边界

不证明意识/主观体验；项目主题是短生活短语；没有合法来源时项目为空。
