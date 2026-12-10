# 认知系统实现状态：九类算子 + 六层

状态：**契约化执行骨架 + 声明级审计；闭合证明与 live 行为接入未完成。**
本文按“已实现 / 证据层级 / 未闭合点”报告，不把声明审计写成闭合证明。

## 1. 代码目录

```text
src/L5_cognition/framework/
  state.py             InfoState：表征契约
  representation.py    RepresentationKind/语法/Owner/StateStore
  events.py            六类 EventSource + CognitiveEvent
  scheduler.py         route/operator/executable 三分
  meta.py              观察 + META_REQUEST 打断
  exit.py              ExitLayer + ExitRequest
  executor.py          OperatorExecutor + EpisodicStore
  contracts.py         TransitionContract + ContractRegistry
  coverage.py          声明矩阵 + 状态机性质 + 反例种子
  composition.py       CompositionRunner：线性组合语义
  legacy_adapter.py    P2 heard → shadow event
  runtime.py           事件→仲裁→执行→出口/trace
src/L5_cognition/operators.py
  OperatorClass / OperatorRecord / ACTION_TO_CLASS
```

## 2. Runtime 数据流

```text
CognitiveEvent(payload={record, inputs, context?})
  → Scheduler.arbitrate()
  → Arbitration(route, operator, executable)
  → MetaLayer.observe()
  → OperatorExecutor.execute(record, inputs, context)
  → OperatorResult
      → ExitRequest → ExitLayer
      → emitted event → Runtime.outbox
  → Runtime.trace
```

- payload 无 record：`operator=None, executable=False`，只仲裁不执行；
- payload 有 record：Runtime 校验 `arbitration.operator == record.op_class`；
- `route` 只是事件源建议，不是执行意图。

## 3. 九类算子

`OperatorExecutor` 只接受 `OperatorRecord`；旧 `MentalAction` 字符串抛
`TypeError`。九类各有一条最小可执行路径；不支持的操作返回 `ok=False`。

| 类 | 操作 | 状态 |
|---|---|---|
| I 门控 | select/inhibit/amplify/switch | 最小可用 |
| II 保持 | refresh/protect/hold | 最小可用 |
| III 变换 | recode/decompose/recompose | 最小可用 |
| IV 关联 | compare/match/bind 等 | 最小可用 |
| V 赋值 | confidence/valence/salience/provenance | 最小可用 |
| VI 生成 | hypothesis/predict | 标记 generated，非语义推理 |
| VII 固化/提取 | encode/retrieve/reconstruct/decay | EpisodicStore |
| VIII 输出 | language/action/plan | 结构化 ExitRequest |
| IX 元操作 | monitor/evaluate/interrupt | 最小可用 |

## 4. 表征语法与所有权

- `RepresentationKind`：atom / sequence / relation / trace / goal / marker；
- `validate()`：handle/version、atom 无 refs、relation 至少两 refs、
  sequence 形态、trace provenance；
- `Owner`：workspace / long_term / meta / exit；
- `StateStore`：单 owner、错 owner 写入拒绝、write 递增 version、
  snapshot 深拷贝隔离。

## 5. 状态转移契约与 target

- `TransitionContract`：输入界、requires/ensures/failures、idempotent、
  produces、前后置谓词；
- `strict_contracts=True` 默认；前置/后置失败抛 `ContractViolation`；
- `structure/time_position` 写入输出；显式 destination 必须等于 produces；
- `workspace` 是迁移通配，不覆盖 language/long_term/meta；
- target 只在 `gate.select` / `consolidate.retrieve` 接受 handle；
  其他算子传非通配 target 抛 `OperatorError`。

## 6. CompositionRunner

线性有序：每步消费上一步输出；失败即停；返回
`completed/failed_step/error/rolled_back/results/exit_requests`。

契约：

- 回滚同时恢复 `EpisodicStore` + 可选 `StateStore` workspace；
- `rolled_back=True` 丢弃未提交 `ExitRequest`；
- 首步失败：`completed=0, results=[], exit_requests=[], rolled_back=True`；
- unsupported/契约失败显式传播。

限制：没有依赖图、并行、部分提交语义。

## 7. 证据层级

`coverage.py` 的 54 格矩阵（6 事件 × 9 算子）带：

```text
has_contract
has_executor
has_semantic_test
has_counterexample
semantic_verified
```

当前只有 `has_contract` / `has_executor` 有值；语义测试、反例、验证均未填。
`declared_only=True, proof=False, verified=False`。

状态机性质：`every_event_routed`、`every_operator_has_destination`、
`conflict_has_arbitration`、`no_record_no_execution`。

外部反例库只有种子，不是外部证明：
`docs/2026-12-10_counterexamples_seed.md`。

## 8. 测试证据

框架专项测试（12 个文件）合计 **57** 个用例；  
全量 `tools/run_suite.py` 为 **136/136**，包含项目原有其他测试。
数字不同不是矛盾：136 不是“框架专项计数”。

- 契约测试：contracts/executor/runtime/scheduler
- 语义测试：composition/target/representation
- live 证据：P2 shadow（见 legacy 文档）
- 声明审计：coverage（不是证明）

## 9. 未闭合点

1. 矩阵是声明级；外部反例库未建；语义正确性未验证。
2. Composition 只有线性；依赖图/并行/部分提交未做。
3. target 只覆盖 gate/retrieve；这是显式限制，不再静默通配。
4. 六类事件源完备性未论证；内部时钟/感知未接。
5. 调度只有单次裁决，缺抢占/配额/取消/超时/饥饿。
6. 元层边界、LLM 回流可检查断言未契约化。
7. 旧 MentalAction 只是迁移层；任务用 Composition。
