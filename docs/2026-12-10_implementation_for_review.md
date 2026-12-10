# 认知系统实现说明：九类算子 + 六层

状态：**骨架 / 可审查原型，不是已接入 live 的完整认知系统。**
目的：让 web DS 审阅“九类算子 × 六层”的落地方式，而不是评一个未完成的意识系统。

## 1. 已实现的目录

```text
src/L5_cognition/framework/
  state.py       InfoState：表征层契约
  events.py      六类 EventSource + CognitiveEvent
  scheduler.py   Scheduler.arbitrate()：优先级裁决 + workspace owner
  meta.py        MetaLayer：观察仲裁、发 META_REQUEST 打断
  exit.py        ExitLayer / ExitRequest：结构化出口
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

## 2. 实际数据流

```text
CognitiveEvent
  → Scheduler.submit()
  → Scheduler.arbitrate()
  → Arbitration(event, operator, priority, reason)
  → MetaLayer.observe()
  → CognitiveRuntime.trace
  → 未来：算子执行 → ExitRequest
```

目前 `CognitiveRuntime.tick()` **只完成事件到仲裁**，还没有执行九类算子。
`ExitLayer` 只是结构化请求容器，P4/LLM 渲染器还没有接。

## 3. 九类算子的代码状态

| 类 | 当前映射 | 执行状态 |
|---|---|---|
| I 门控 | ATTEND / INHIBIT | 旧 cycle 部分可执行 |
| II 保持 | 无 | 只有 Composition 记录 |
| III 变换 | 无 | 只有 Composition 记录 |
| IV 关联 | 无 | 只有 Composition 记录 |
| V 赋值 | APPRAISE | 只打标签，未做置信/效价/来源 |
| VI 生成 | SIMULATE | 空操作，未生成假设 |
| VII 固化/提取 | ENCODE / RETRIEVE | 部分可执行 |
| VIII 输出 | EXPRESS | 只有语言请求，无决策/计划 |
| IX 元操作 | MONITOR / RECONCILE | 部分可执行 |

这说明：**九类是分类和记录骨架，不是九类都已实现。**
旧 `MentalAction` 和九类不是一一对应；映射只用于迁移，不应反过来把旧动作当成九类。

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
```

全量：`tools/run_suite.py` 当前 **126/126**。
这些是契约/单元测试，不是 live 行为证明。

## 7. 请 web DS 重点挑刺

1. 九类是否真的穷尽信息状态转移？有没有反例落入“不属任何类”？
2. `II 保持` 与 `VII 固化` 的边界是否足够清楚？
3. `III 变换` 与 `VI 生成` 的边界是否会被“重建”混淆？
4. 调度层只做单次优先级裁决，是否足以称为“调度闭合”？
5. 元层独立后，谁监控元层本身？是否需要二级元层，还是明确限制？
6. 旧 `MentalAction` 映射到九类，会不会把“策略名”伪装成“算子类”？
7. 三闭合要怎样验证？需要覆盖矩阵、反例集，还是形式化状态机？
8. 事件层如何避免“内部时间事件风暴”，同时保持连续？

## 8. 下一步（未做）

1. 为九类各写一个最小可执行 `Operator.apply(InfoState) -> OperatorResult`；
2. 把旧 `MentalAction` 适配为算子记录，而不是继续新增动作；
3. 接内部时钟/感知到 Event 层；
4. 补调度抢占/资源配额；
5. 元层独立循环；
6. P4 只接结构化 `ExitRequest`。

## 9. 明确边界

- 这还不是“她有认知”；
- 九类分类本身不等于闭合；
- 现有 live P2/P4 仍跑旧扁平 cycle；
- 未接 LLM 身份、未接外部模型依赖。
