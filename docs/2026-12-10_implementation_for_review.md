# 认知系统实现状态：九类算子 + 六层

状态：**骨架 / 可执行原型，尚未接 live P2/P4。**
本文报告已实现内容、证据和未闭合点，供外部评估。

## 1. 代码目录

```text
src/L5_cognition/framework/
  state.py             InfoState：表征契约
  representation.py    RepresentationKind/语法/Owner/StateStore
  events.py            六类 EventSource + CognitiveEvent
  scheduler.py         优先级仲裁 + workspace owner
  meta.py              观察 + META_REQUEST 打断
  exit.py              ExitLayer + ExitRequest
  executor.py          OperatorExecutor + EpisodicStore
  legacy_adapter.py    heard text → InfoState+CognitiveEvent（P2 shadow）
  contracts.py         TransitionContract + ContractRegistry
  coverage.py          覆盖审计器 + CounterexampleSet
  composition.py       Composition：任务 = 算子记录组合
  runtime.py           事件→仲裁→执行→出口/trace
src/L5_cognition/operators.py
  OperatorClass / OperatorRecord / ACTION_TO_CLASS
tests/
  test_cognitive_framework.py
  test_operators.py
  test_operator_executor.py
  test_operator_contracts.py
  test_representation_grammar.py
  test_runtime_execution.py
```

## 2. Runtime 数据流

```text
CognitiveEvent(payload={record, inputs, context?})
  → Scheduler.submit()
  → Scheduler.arbitrate()
  → MetaLayer.observe()
  → OperatorExecutor.execute(record, inputs, context)
  → OperatorResult
      → ExitRequest → ExitLayer
      → emitted event → Runtime.outbox
  → Runtime.trace
```

没有 `OperatorRecord` 的事件只仲裁，不执行；Runtime 不伪装“处理过”。

### 调度/执行一致性（新增）

`Arbitration` 现在区分：

- `route`：事件源给出的路由建议
- `operator`：payload 中 `OperatorRecord` 的实际类
- `executable`：无 payload record 时为 False，route 不能充当 operator

Runtime 在执行前防御性检查：`arbitration.operator` 必须等于 record 的类，
否则记 `execute_error`，不执行。P2 shadow 日志因此显示：

```text
event=gate operator=transform class=transform ok=True
```

### target 进入算子语义（新增）

- `target` 匹配输入 handle 时：gate 选择该状态，consolidate.retrieve 使用该
  handle；
- 未知 target 明确 `OperatorError`；
- 迁移通配 target/heard 等仍保留，但不再假装 target 只是日志字段。

## 3. 九类算子状态

`OperatorExecutor` 只接受 `OperatorRecord`；旧 `MentalAction` 字符串抛
`TypeError`。九类各有一条最小可执行路径；不支持的操作返回 `ok=False`。

| 类 | 操作 | 当前状态 |
|---|---|---|
| I 门控 | select/inhibit/amplify/switch | 最小可用 |
| II 保持 | refresh/protect/hold | 最小可用 |
| III 变换 | recode/decompose/recompose | 最小可用 |
| IV 关联 | compare/match/bind 等 | 最小可用，输出关系结构 |
| V 赋值 | confidence/valence/salience/provenance | 最小可用 |
| VI 生成 | hypothesis/predict | 最小可用，标记 generated；非语义推理 |
| VII 固化/提取 | encode/retrieve/reconstruct/decay | 最小可用，EpisodicStore |
| VIII 输出 | language/action/plan | 最小可用，输出 ExitRequest |
| IX 元操作 | monitor/evaluate/interrupt | 最小可用，interrupt 进 outbox |

## 4. 状态转移契约

`framework/contracts.py` 给九类各一条 `TransitionContract`：

- `min_inputs/max_inputs`
- `requires/ensures/failures`
- `idempotent`
- `produces`
- 前置/后置谓词

`OperatorExecutor(strict_contracts=True)` 是默认。前置失败抛
`ContractViolation`；后置失败也抛。当前默认九类最小路径全部通过。

### 五元组约束（新增）

- `structure` / `time_position` 会写入输出 `InfoState`；
- 显式 `destination` 必须与契约 `produces` 一致，否则 `ContractViolation`；
- `workspace` 仅作为旧记录迁移通配，不覆盖 `language/long_term/meta`；
- 输出后置检查同时验证实际 destination 与契约 produces。

## 5. 表征语法与所有权

`framework/representation.py`：

- `RepresentationKind`：atom / sequence / relation / trace / goal / marker
- `InfoState` 带 `kind/refs/version/mutable`
- `validate()` 检查 handle、version、atom 无 refs、relation 至少两 refs、
  sequence 形态、trace provenance
- `Owner`：workspace / long_term / meta / exit
- `StateStore`：
  - 一个 handle 仅一个 owner
  - 错 owner 写入抛 `OwnershipError`
  - write 递增 version
  - snapshot 深拷贝隔离

## 6. 六层落地状态

| 层 | 代码 | 已实现 | 未实现 |
|---|---|---|---|
| 表征 | `InfoState`/`representation` | 语法、所有权、版本 | 与旧 WM/记忆结构接线 |
| 算子 | `OperatorRecord`/`executor` | 九类最小执行、strict contracts | 完整语义、五元组约束 |
| 事件 | `EventSource` | 六类事件、入队 | 内部时钟、感知 |
| 调度 | `Scheduler` | 优先级、reason、owner | 抢占、配额、取消/超时、饥饿 |
| 元层 | `MetaLayer` | 观察、打断请求 | 独立循环、质量评估 |
| 出口 | `ExitRequest` | 结构化请求 | P4/LLM 渲染、回流禁令测试 |

## 7. 测试证据

### Coverage matrix / state-machine properties（新增）

`coverage.py` 输出：

- 6 事件源 × 9 算子 = 54 格矩阵，每格带 route/operation/destination/
  has_contract/has_executor；
- 状态机性质：
  - every_event_routed
  - every_operator_has_destination
  - conflict_has_arbitration
  - no_record_no_execution
- `declared_only=True`、`proof=False`：这是声明级审计，不是闭合证明。

测试 `test_coverage_audit.py` **8/8**。

### Composition 语义（新增）

`CompositionRunner`：

- 线性有序执行，每步消费上一步输出；
- 失败立即停止；
- 返回 `completed/failed_step/error/rolled_back/results/exit_requests`；
- 回滚同时恢复 `EpisodicStore` 与可选 `StateStore` workspace；
- rolled_back=True 时丢弃未提交 `ExitRequest`；首步失败 `completed=0, results=[], exit_requests=[]`；
- unsupported/契约失败显式传播。

测试 `test_composition_semantics.py` **7/7**。

### target 语义（收紧）

- 只有 `gate.select` 与 `consolidate.retrieve` 接受 handle target；
- 其他算子传非通配 target → `OperatorError`，不静默通配。

测试 `test_target_selection.py` **4/4**。

```text
test_cognitive_framework.py     6/6
test_operators.py               6/6
test_operator_executor.py       5/5
test_operator_contracts.py      4/4
test_representation_grammar.py  5/5
test_runtime_execution.py       4/4
test_five_tuple_execution.py    4/4
test_scheduler_route.py         2/2
test_legacy_adapter.py          2/2
test_coverage_audit.py          8/8
test_target_selection.py        4/4
test_composition_semantics.py   7/7
全量 tools/run_suite.py         136/136
```

这些是契约/单元测试，不是 live 行为证明。

## 8. 未闭合点（按硬缺口排序）

1. 覆盖矩阵/状态机性质已可执行，但仍是**声明级审计**：每格只证明契约/执行器/目的地存在，未证明语义正确；外部反例库未建立。
2. Composition 只有**线性有序**语义：依赖图、并行、部分提交/回滚边界未做；回滚只覆盖 EpisodicStore，不覆盖 StateStore workspace。
3. target 已能选择 handle，但只覆盖 gate/retrieve；bind/compare/encode/reconstruct 等未定义，未定义者目前仍按通配处理，不满足“未定义显式拒绝”。
3. 三闭合判据：覆盖矩阵、反例集、状态机性质尚未建立。
4. 事件源完备性：六类事件未论证穷尽；内部时钟未接。
5. 调度闭合：单次优先级裁决不等于抢占/取消/饥饿/优先级反转处理。
6. 元层边界：监控指标、质量判据、打断条件、谁监控元层未定。
7. LLM 回流禁令：只有单向接口，缺“前五层不持有 LLM 句柄”的可检查断言。
8. 旧 MentalAction 仍只是迁移层；任务应用 Composition。

## 9. 明确边界

- 这是“她有认知”的证明？不是。
- 九类分类不等于操作闭合。
- 现有 live P2/P4 仍跑旧扁平 cycle；六层 framework 只在 P2 shadow 中执行并写 trace。
- 未接 LLM 身份或外部模型依赖。
- Shadow 接入证据与限制见 `2026-12-10_legacy_shadow_integration.md`。
