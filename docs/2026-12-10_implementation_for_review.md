# 认知系统实现说明：九类算子 + 六层

状态：**骨架 / 可审查原型，不是已接入 live 的完整认知系统。**
目的：让 web DS 审阅“九类算子 × 六层”的落地方式，而不是评一个未完成的意识系统。

## 1. 已实现的目录

```text
src/L5_cognition/framework/
  state.py       InfoState：表征层契约
  representation.py  RepresentationKind/语法校验/Owner/StateStore
  events.py      六类 EventSource + CognitiveEvent
  scheduler.py   Scheduler.arbitrate()：优先级裁决 + workspace owner
  meta.py        MetaLayer：观察仲裁、发 META_REQUEST 打断
  exit.py        ExitLayer / ExitRequest：结构化出口
  executor.py    OperatorExecutor：九类最小执行器、EpisodicStore
  contracts.py   TransitionContract/ContractRegistry：strict 默认启用
  composition.py Composition：具体任务 = 算子记录组合
  runtime.py     CognitiveRuntime：事件→调度→元层→trace
src/L5_cognition/operators.py
  OperatorClass：九类操作
  OperatorRecord：五元组
  ACTION_TO_CLASS：旧 MentalAction 到九类的映射
tests/
  test_cognitive_framework.py  六层契约 6/6
  test_operators.py            九类/配方 6/6
```

## 5. 实际数据流

```text
CognitiveEvent(payload={record, inputs, context?})
  → Scheduler.submit()
  → Scheduler.arbitrate()
  → Arbitration(event, operator, priority, reason)
  → MetaLayer.observe()
  → OperatorExecutor.execute(record, inputs, context)
  → OperatorResult
      → ExitRequest? → ExitLayer
      → emitted event? → Runtime.outbox
  → CognitiveRuntime.trace
```

无 `OperatorRecord` 的事件只做裁决，不做执行。Runtime 不伪装“处理过”。
这里仍不是 live：事件源还没有内部时钟，P2/P4 也还没接。

## 3. 九类算子的代码状态

`OperatorExecutor` 已提供统一入口：只接受 `OperatorRecord`，拒绝旧
`MentalAction` 字符串；九类各有一条最小执行路径。它不是九类语义齐全。

| 类 | 当前执行路径 | 执行状态 |
|---|---|---|
| I 门控 | select/inhibit/amplify/switch | 最小可用 |
| II 保持 | refresh/protect/hold | 最小可用 |
| III 变换 | recode/decompose/recompose | 最小可用 |
| IV 关联 | compare/match/bind/... 关系结构 | 最小可用 |
| V 赋值 | confidence/valence/salience/provenance | 最小可用 |
| VI 生成 | hypothesis/predict，标记 generated | 最小可用、非语义推理 |
| VII 固化/提取 | encode/retrieve/reconstruct/decay | 最小可用，EpisodicStore |
| VIII 输出 | language/action/plan，ExitRequest | 最小可用 |
| IX 元操作 | monitor/evaluate/interrupt | 最小可用 |

未支持的操作返回 `ok=False`，不伪造语义。

**关键限制**：执行器已接进 Runtime，但 Runtime 还没有内部时钟和感知接线；
事件要先被外部构造并携带 `OperatorRecord+inputs`。旧 `MentalAction` 仍只是迁移层。

test_runtime_execution.py: 4/4
  - tick 执行 gate
  - output 进入 ExitLayer
  - 无 record 只仲裁
  - meta interrupt 进入 outbox


## 4. 六层的代码状态

| 层 | 代码 | 已实现 | 未实现 |
|---|---|---|---|
| 表征 | `InfoState` | 字段/去向/时序/结构 | 与旧 WM/记忆结构接线 |
| 算子 | `OperatorRecord` | 五元组/组合 | 九个统一执行器 |
| 事件 | `EventSource` | 六类事件/入队 | 内部时钟、感知接线 |
| 调度 | `Scheduler` | 优先级、日志、owner | 抢占、资源配额、饥饿策略 |
| 元层 | `MetaLayer` | 观察、打断请求 | 独立循环、质量阈值（非健康阈值） |
| 出口 | `ExitRequest` | 结构化请求 | P4/LLM 渲染、回流禁令测试 |

## 5. 设计选择与理由

1. **算子不是功能名**：`OperatorRecord` 只记录“类 × 操作 × 对象 × 结构 × 去向 × 时序”，避免“理解/思考”变成新动作名。
2. **具体任务用 Composition**：记忆只是验证例子；任何任务都应写成算子记录组合，而不是新模块。
3. **事件先行**：六类事件里 `INTERNAL_TIME` 是一等源，避免只有输入才醒。
4. **调度必须有记录**：每次 tick 产生一个 `Arbitration`，包含 reason 和 workspace owner；没有裁决记录就不算调度。
5. **元层独立**：`MetaLayer` 只观察和发打断事件，不替代内容算子。
6. **LLM 不在前五层**：`ExitRequest` 之前没有 LLM 依赖；LLM 未来只能做出口渲染/翻译。
7. **不证明三闭合**：当前只验证接口与单次仲裁，不声称已经闭合。

## 6. 测试证据

```text
test_cognitive_framework.py: 6/6
  - 六类事件都能入队并被仲裁
  - 高优先级先裁决，低优先级保留
  - 元层能观察并请求打断
  - 出口是结构化的，渲染器在外
  - InfoState 因子齐全
  - recall 能写成 Composition

test_operators.py: 6/6
  - remember/recall/maintain 是算子组合
  - 记录均含五元组字段
  - 旧动作能映射到九类
  - self-model 记录 last_operator_class

test_operator_executor.py: 5/5
  - 九类都能 dispatch
  - 旧 MentalAction 字符串被拒绝
  - EpisodicStore encode/retrieve 往返
  - 输出是结构化 ExitRequest
  - 未支持操作显式失败

test_representation_grammar.py: 5/5
  - atom/relation 语法
  - 非法 handle 拒绝
  - 错误 owner 写入拒绝
  - version 递增
  - snapshot 隔离

test_operator_contracts.py: 4/4
  - 九类契约存在
  - 前置拒绝
  - 后置通过
  - 幂等元数据
```

全量：`tools/run_suite.py` 当前 **126/126**。
这些是契约/单元测试，不是 live 行为证明。

## 7. 请 web DS 重点挑刺

1. 九类是否真的穷尽信息状态转移？有没有反例落入“不属任何类”？
2. `II 保持` 与 `VII 固化` 的边界是否足够清楚？
3. `III 变换` 与 `VI 生成` 的边界是否会被“重建”混淆？
4. Runtime 只做单次优先级裁决，是否足以称为“调度闭合”？
5. 元层独立后，谁监控元层本身？是否采用有限自检 + 外部看门狗，而不是二级元层？
6. 旧 `MentalAction` 映射到九类，是否仍会把“策略名”伪装成“算子类”？
7. 三闭合要怎样验证？覆盖矩阵、反例集、还是形式化状态机？
8. 内部时间事件如何节流/合并/衰减，避免事件风暴？
9. 执行器返回 `ExitRequest` 后，如何测试 LLM 输出不会反向污染算子、调度、元状态？

## 8. 下一步（未做）

1. 五元组约束力：执行器按 class+operation 执行，structure/destination/time_position 仍未真正约束路径；
2. Composition 语义：时序、依赖、失败传播、回滚；
3. 三闭合的覆盖矩阵 + 反例集 + 状态机性质；
4. 内部时钟 / 感知接线，让 Runtime 自己持续 tick；
5. 调度抢占/资源配额/取消/超时/饥饿策略；
6. 元层独立循环 + 质量评估；
7. P4 只接结构化 `ExitRequest`，补 LLM 回流禁令测试；
8. 旧 `MentalAction` 只做迁移层，任务用 Composition。

## 9. 明确边界

- 这还不是“她有认知”；
- 九类分类本身不等于闭合；
- 现有 live P2/P4 仍跑旧扁平 cycle；
- 未接 LLM 身份、未接外部模型依赖。
