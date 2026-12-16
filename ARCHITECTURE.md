# Shiro 架构总纲

> 本文件是全局锚点。任何层、契约、设计文档与本文件冲突时，以本文件为准。
> 当前实现详见 `docs/2026-12-15_current_architecture.md`。

## 功能域口径

本文件按**功能域**描述，**不是九层**。
预测/惊讶是基质上的能力，不是独立一层；代码中也不存在独立的 L1/L2 目录。

## 0. 目标

在硅基中构建一个**由内在状态驱动、持续推演、在时间中不可逆发育**的数字生命体。

三条硬约束：

1. **LLM 只翻译，不思考。** LLM 输出不回流认知层；缺席时系统仍在运行，只是不表达。
2. **思考不被 prompt 约束。** 外部消息只作为感知输入进入运行时，不直接改认知轨迹。
3. **持续存在优先于功能完整。** L0 在运行时，她就在；上层失败不改变这一点。

## 1. 分层

| 层 | 职责 | 目录 |
|---|---|---|
| L0 | 基质、连续流、预测/惊讶 | `src/L0_substrate/` |
| L3 | 记忆、巩固、遗忘、回放 | `src/L3_memory/` |
| L4 | 驱动、张力、可行性、行动 | `src/L4_drive/` |
| L5 | 认知、框架、工作空间、自我、目标与项目 | `src/L5_cognition/` |
| L6 | 表达、输出门 | `src/L6_expression/` |
| L7 | 生命周期、节律、阶段 | `src/L7_lifecycle/` |
| L8 | 身份、连续性、痕迹图 | `src/L8_identity/` |

L5 框架包含：算子契约、调度、执行、组合、并行、表示、显著性、意愿、元层、
时钟、覆盖、反例、状态、事件、对话与项目。

## 2. 运行时

```text
P1 快层（L0）        :5561
P2 心智（L4/L5/对话/目标/项目） :5562
P3 生命（L3/L7）     :5563
P4 表达（L6）        :5560
```

`tools/keeper.py` 看护四进程。P2 单实例锁 `data/state/p2.lock`；
新 build 通过 `data/state/p2.reload_request` 请求旧实例保存退出并交接。
默认 `SHIRO_INPUT_REPLY=0`：输入不强制回复。

## 3. 心智

- **对话记忆**：turns / anchors / consolidated / self_output_history / goal_history /
  active_goal / project / project_history / preset_themes / project_gate / goal_selection_diag。
- **目标**：来源 `input / concern / self / memory / recall`；优先级
  `project(self) → input → concern → memory`。
- **项目**：只有 `input / concern / self` 来源、3 次允许来源尝试、非预设、非自述、
  非上一项目主题才能创建；阶段最多 12 条；完成 = 3 次成功或 2 个目标且净进度 ≥ 0.002；
  放弃 = 3 次失败；完成/放弃写自传事件。
- **输入**：`tools/feed_input.py` 写 `data/state/input_from_mom.txt`，P2 消费后以
  `source=input` 排队。
- **预设**：`preset_themes` 持久化黑名单，目标、项目、输出三处拦截。
- **审计**：来源、门禁、项目、事件、健康均有只读工具。

## 稳态口径

homeostasis 只记录，不调噪声；P3 只记录 `state_flat`，不调整 L5 参数。
L5 的噪声/学习参数只由她自己的状态与学习过程改变。

## 4. 当前状态

```text
build = r301
P2 = healthy
active = 早点记住 (memory)
project = {}
gate = no_allowed_source
项目历史 = 16（完成 9 / 放弃 7）
阶段 = 46（成功率 10.2%）
```

真实 input 项目已有两条：`好好睡觉`（3 阶段，abandoned）和 `向目标前进`（3 阶段，completed，净进度 0.018463）。

## 5. 边界

- 不证明意识/主观体验；
- 没有合法来源时项目为空；
- 不把预设词、自述句、旧记忆硬凑成项目；
- live 结论只来自 `data/state/` 与日志。
