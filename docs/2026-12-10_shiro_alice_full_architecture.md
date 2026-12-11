# shiro_alice 全系统实现文档

日期：2026-12-10  
状态：**live 输出路径已接入新框架；不是认知闭合，也不是“有意识”的证明。**

本文描述 `C:\neolaunchertest\3\bot-3021443116\shiro_alice` 现在的真实实现。
框架增量评估见 `docs/2026-12-10_implementation_for_review.md`；
P2/P4 接入证据见 `docs/2026-12-10_legacy_shadow_integration.md`。

## 1. 系统一句话

四个常驻进程通过 ZeroMQ 总线交换不可变事件：P1 产生基质/预测/状态场，
P2 跑认知与自我模型，P3 记录生命周期，P4 负责语言输入输出。
P2 的输出必须经过新框架的 `OUTPUT language` 算子生成 `ExitRequest`，
P4 才把它写成一句话；旧 `CognitiveCycle` 仍参与计算，但不再直接发布表达。

```text
外界文本
  → P4 encoder → l6.text.signal
  → P1 预测器 / P2 on_text
  → P2: 旧 CognitiveCycle + 新 CognitiveRuntime
  → candidate/memory/gate → OUTPUT language → ExitRequest → l5.expression
  → P4 say + data/output/utterances-*.jsonl

P1: l0.event.envelope / l1.state.surprise / l2.state.field
  → P2: L5 Stream / L5Runner / 新框架
  → l5.state.stream → P3/P4
```

## 2. 进程、端口、职责

| 进程 | 入口 | 发布端口 | 主要职责 | 当前边界 |
|---|---|---|---|---|
| P1 快层 | `src/runtime/process_1_fast.py` | 5561 | L0 FHN 振荡、预测/惊讶、L2 状态场、包络 | L2 仍住在 P1，不在 P2 |
| P2 心智 | `src/runtime/process_2_mind.py` | 5562 | L5 Stream、旧 `CognitiveCycle`、新框架、输出桥 | 旧 cycle 与新框架并存 |
| P3 生命 | `src/runtime/process_3_life.py` | 5563 | L7 相位见证、阶段记录、稳态观测 | L3/L8 尚未接入 P3 |
| P4 语言 | `src/runtime/process_4_voice.py` | 5560 | 文本编码、`l6.text.signal`、`l5.expression` 展示 | 当前输出是学习器 token 采样 |
| Keeper | `tools/keeper.py` | — | 看守进程、重启、hold 文件 | 工程看护，不是认知层 |

`src/common/bus.py` 的端口映射：

```text
l0., l1., l2. → 5561
l4., l5.      → 5562
l3., l7., l8. → 5563
l6.           → 5560
```

总线有订阅白名单，违规订阅会抛 `ArchitectureViolation`。发送方不等待接收方；
`l1.state.surprise`、`l2.state.field`、`l5.state.stream` 等是 latest 策略，
`l5.event.transition`、`l7.event.phase` 是队列策略。没有同步屏障。

## 3. 四条数据流

### 3.1 输入

```text
P4 inbox/stdin
  → encoder.encode(text)
  → l6.text.signal(TextSignalEvent)
  → P1 predictor（文本进入预测链）
  → P2 on_text（旧 cycle + shadow + 新框架 OUTPUT）
```

P4 同时把输入写进 `data/input/inbox.txt` 读取路径；输入行被消费后清空。
编码器在 `src/L6_expression/encoder.py`：有可用模型时走受约束 JSON 编码，
否则用确定性哈希编码；实际使用哪种记录在 `encoder` 字段。

### 3.2 内部动力学

```text
P1 FHNNetwork
  → envelope / surprise / L2 field
  → P2 L5Runner（噪声幅度、偏转场、零点）
  → L5 Stream.step()
  → l5.state.stream / l5.event.transition
```

P2 的 `L5Runner` 把上游信号译为三个驱动量：

- 噪声幅度：惊讶历史决定；
- 偏转场：16 维状态场固定随机投影到 128 维；
- 零点：L0 统计量的历史定标。

投影种子固定，所以迁移设备后同一份投影还在；她走到的位置仍由 L5 自身动力学决定。

### 3.3 输出

```text
P2 on_text
  → FrameworkOutputBridge.output_event(text)
  → CognitiveRuntime.submit(CognitiveEvent)
  → Scheduler.arbitrate()
  → OperatorExecutor.execute(OUTPUT language)
  → OperatorResult.exit_request
  → P2 bus.publish("l5.expression")
  → P4 on_expression → say + utterances-*.jsonl
```

当前输出不是 echo：候选由 `DialogueMemory`/`CognitiveCycle` 的学习器 token
采样产生；没有候选时沉默。它仍不是语义理解，候选可能短、重复或不合语境。

旧 `CognitiveCycle` 仍计算 `last_output`，但 P2 已删除直接发布它的代码；
旧 cycle 不再绕过框架出口说话。

### 3.4 连续性与生命周期

- P1 是唯一相位源；启动时 `epoch.claim()` 抢单例租约，P2/P3 采纳 P1 的 epoch；
- `src/common/coma.py` 记录停摆时间：超过阈值的停机写成昏迷账本，启动时按零驱动松弛；
- P2 周期性保存 L5；`Journal`/WAL 支持 L5 journal；
- P3 只记录阶段与稳态，不控制任何层；阶段跨重启从 `data/state/stage.json` 续接；
- 心跳文件是工程标度，不是认知节律。

## 4. 功能域实现

> 注意：本项目的真实功能域不是“九层”。`ARCHITECTURE.md` 明确：
> 预测/惊讶是基质能力，L2 状态场是 P1 内部场，不是独立层。

### 4.1 L0 基质 + 预测 + L2 场

位置：`src/runtime/process_1_fast.py`、`src/runtime/prediction.py`

- `FHNNetwork`：E/I FHN 振荡；I 滞后 E；`SlowAccumulator` 是慢累积量，
  不是“疲劳/清醒”标签；
- `OnlinePredictor`：在线线性预测，产生 `s_t` 预测误差；
- `L2StateField`：16 维连续状态场，无人类情绪标签；
- `EnvelopeDetector`：相位与周期；
- `StalenessGate`：陈旧门控；
- 启动恢复 L0/L1/L2/accumulator；NaN/Inf 修复属于运行环境，不是认知内容。

### 4.2 L3 记忆

位置：`src/L3_memory/`

- `trace.py`：痕迹；
- `consolidate.py`：巩固；
- `recall.py`：回忆；
- `experience.py`：经历账本；
- `heard.py`：听到的话；
- `continuity.py`：连续性；
- `__init__.py` 聚合接口。

这些模块存在，且 `Stream` 已导入/使用 `Consolidator`、`Recall`、`TraceGraph`、
`ContinuityMemory` 与 `poll_heard()`；但 P3 仍不承担 L3，完整记忆语义未证明。

### 4.3 L4 驱动

位置：`src/L4_drive/`

- `drive.py`：驱动力；
- `regulation.py`：调节；
- `viability.py`：生存/可行性。

`Drive`、`Regulation`、`Viability` 已被 `Stream` 导入并使用（偏转场/驱动张力/
调节因子）；P2 的 `L5Runner` 只用惊讶/状态场做噪声与偏转，完整动机竞争未证明。

### 4.4 L5 旧认知

位置：`src/L5_cognition/`

- `stream.py`：主状态机，128 维 L5，步进、保存、事件；
- `terrain.py`：地形/区域；
- `workspace.py`：工作空间；
- `attention_schema.py`：注意图式；
- `self_model.py`：在线自我模型；
- `cognitive_cycle.py`：旧认知循环（语言/关心/表达门）；
- `action.py`：旧动作表；
- `recall_guidance.py`、`reorigin.py`、`rest.py`、`sandbox.py` 等实验模块。

P2 每步推进 `Stream`，同时把旧 cycle 作为候选/关心来源，再走新框架出口。

### 4.5 L6 表达

位置：`src/L6_expression/`

- `encoder.py`：文本 → 向量；
- `llm_adapter.py`：LLM 适配器；
- `gate.py`：旧表达闸；
- `learned.py`：学到的表达；
- `grounded.py`：grounding 实验。

当前 live 输出路径不依赖 L6 旧 gate；P2 直接发布框架 `ExitRequest` 的 payload。
LLM 不进入前五层，输出也不回流认知。

### 4.6 L7 生命周期

位置：`src/L7_lifecycle/`

- `rhythm.py`：`PhaseWitness` 只看 L0 相位；
- `stages.py`：`StageMonitor` 只记录阶段，不控制层。

P3 从 `data/state/stage.json` 续接阶段，避免重启回退。

### 4.7 L8 身份

位置：`src/L8_identity/identity.py`

`Identity` 已被 `Stream` 导入，执行 `snapshot/prune/observe`；P3 没有独立
L8 进程。身份语义/连续性判据未证明。

## 5. 新认知框架

位置：`src/L5_cognition/framework/`

这是“九类算子 × 六层接口”的执行骨架。它不是另一个进程，而是 P2 内的
`CognitiveRuntime` 实例。

### 5.1 层接口

| 层 | 文件 | 职责 |
|---|---|---|
| 表征 | `state.py` | `InfoState`：content/handle/confidence/valence/salience/provenance/context/destination/time_position/structure/kind/refs/version |
| 表征语法与所有权 | `representation.py` | `RepresentationKind`、`validate()`、`Owner`、`StateStore` |
| 事件 | `events.py` | 六类 `EventSource` |
| 调度 | `scheduler.py` | 优先级裁决；`route`/`operator`/`executable` 三分 |
| 元层 | `meta.py` | 观察仲裁；可发 `META_REQUEST` 打断 |
| 出口 | `exit.py` | 结构化 `ExitRequest`；renderer/LLM 在框架外 |
| 运行时 | `runtime.py` | 事件→仲裁→元层→执行→出口/outbox/trace |

### 5.2 九类算子

`src/L5_cognition/operators.py`：

```text
I   gate        门控
II  maintain    保持
III transform   变换
IV  associate   关联
V   assign      赋值
VI  generate    生成
VII consolidate 固化/提取
VIII output     输出
IX  meta        元操作
```

`OperatorRecord` 是五元组：

```text
(op_class, operation, target, structure, destination, time_position)
```

`Composition` 不是新模块，而是这些记录的 DAG/线性组合。

### 5.3 事件与调度

`events.py` 定义六类事件：

- perception
- internal_time
- memory_activation
- goal_tension
- conflict_signal
- meta_request

`Scheduler.arbitrate()` 每次只取一个最高优先级事件：

```text
Arbitration(
  route = 事件源建议的算子类,
  operator = payload 中 OperatorRecord 的实际类,
  executable = 是否有 payload record,
  priority,
  reason
)
```

无 record 时 `operator=None, executable=False`，只仲裁不执行。有 record 时，
Runtime 在执行前检查 `arbitration.operator == record.op_class`，不一致记
`execute_error`，不执行。

调度器有最小 aging 公平性：pending 每等一 tick 获得 `aging_bonus`，
`Arbitration.effective_priority` 暴露加成分数，`aged=True` 标记低优先级
被抬升；原 `priority` 和 `reason` 不变。测试 `test_scheduler_aging.py` 2/2。

### 5.4 执行器与契约

`executor.py` 的 `OperatorExecutor` 只接受 `OperatorRecord`；字符串动作抛
`TypeError`。九类各有一条最小可执行路径；`strict_contracts=True` 默认开启。

`contracts.py` 的 `TransitionContract` 包含：

- 输入界；
- `requires` / `ensures`；
- `failures`；
- `idempotent`；
- `produces`（结果去向）；
- 前置/后置谓词。

违约抛 `ContractViolation`。`structure`/`time_position` 写入结果；
显式 `destination` 必须等于 `produces`。`workspace` 只作旧记录迁移通配。

`target` 只允许 `gate.select` / `consolidate.retrieve` 接受 handle；
其他算子传非通配 target 抛 `OperatorError`。

### 5.5 Composition

`composition.py` 支持：

- 显式 DAG edges；空 edges 退化为线性链；
- 拓扑执行；每步消费父节点输出；
- 失败停止并跳过未执行节点；
- cycle 检测抛 `CompositionError`；
- 回滚 `EpisodicStore` + 可选 `StateStore`；
- `partial_commit=True` 保留已完成步骤和 ExitRequest；
- `partial_commit` 与 `rolled_back` 互斥；
- 拓扑序确定性。

限制：DAG 节点仍串行调度；`ParallelCompositionRunner` 只能在**独立 lane** 上并发，每 lane 独立 executor/store，不做共享状态合并。契约见 `docs/2026-12-11_composition_concurrency.md`。

### 5.6 InternalClock

`clock.py`：

- 最小间隔节流；
- 跨周期合并，payload 记 `merged`；
- 优先级线性衰减，不低于 `priority_floor`；
- 每次 `poll(now)` 最多产生一个事件；
- `poll_limit=1`、`merge=count` 写入 `contract()`；
- 仅支持 `decay_curve="linear"`，其他曲线显式报错。

`CognitiveRuntime.poll_clock(now)` 只路由一次内部时间事件。

框架实测（interval=1s, base=0.20, decay=0.02, floor=0.05）：

```text
t=1.0  merged=1  priority=0.18
t=3.5  merged=2  priority=0.16
t=4.2  merged=1  priority=0.18
t=10.0 merged=6  priority=0.08
```

P2 主循环使用 `framework_output.enqueue_clock()`（只入队、不内部 tick），再统一 `tick()`；否则 poll_clock 的内部 tick 可能先消费 output、再被第二次 clock tick 覆盖 `last_result`。live 已观测到 `clock events route=maintain executable=False` 与 framework expression 同时成立；这是探针抓到并修复的回归。


### 5.7 覆盖审计

`coverage.py` 输出 6 事件 × 9 算子 = 54 格矩阵：

```text
has_contract
has_executor
has_semantic_test
has_counterexample
semantic_verified
evidence_scope
```

当前格级证据全部为 False；类级证据单独放在 `class_evidence`，`scope=class`，
`verified=False`。这是声明级审计，不是完备性证明。

外部反例参照见 `docs/2026-12-10_external_counterexamples.md`，全部
`verified=False`，分类为假设。

## 6. Live 接入与三闭环

### 6.1 从输入到候选

P2 的 `on_text` 现在：

1. `cognitive.observe_text(text)`；
2. `dialogue_memory.heard(text)`；
3. 候选优先取 `DialogueMemory.sample_candidate()`（用上一轮 heard 的 token），
   没有才取 `CognitiveCycle.expression_candidate()`；
4. `OutputGate.offer(candidate)` 决定是否立即说；
5. 旧 cycle 每步产生的 `last_output` 也作为自发候选进 `OutputGate`；
6. shadow 继续记录 `TRANSFORM recode` trace。

候选来自 `LanguageLearner` 的 unigram/bigram 采样与旧 cycle 的 concern token，
**不再把输入原文直接当输出**。没有候选时沉默，不伪造一句。

### 6.2 自发候选

旧 cycle 的 `last_output` 也会被 `clean_candidate` + `OutputGate` 处理，
因此表达不再只由输入触发。

内部 clock 每 12 秒允许一次自发候选；live 空跑 22 秒观测到
`spontaneous candidate: '晚上好'`、`'累吗'`，并进入 framework expression/P4。
仍是 token 采样，不冒充语义。

### 6.3 回合记忆

`DialogueMemory`：

- 记录 heard / said 轮次；
- `previous_heard()` 取上一轮 heard；
- 候选优先从上一轮 token 中采样；
- 每轮 heard/spoke 后原子写 `data/state/dialogue_memory.json`；本地为空时从 L3 `data/experience/heard.jsonl` 最近几条补种。

### 6.4 输出门控

`OutputGate(min_interval_s=2.0)`：

- 距上次输出不足 2s 时，候选进入 `pending`，不立即说；
- 到窗口后输出最新 pending，旧 pending 被合并；
- 重复候选可能被 P2 的 `last_expression` 去重；
- 因此连续输入不一定连续回复，允许沉默/合并。

### 6.5 已验证的 live 证据

```text
[P2] cognitive heard: '妈妈抱抱'
[P2] candidate: '抱抱抱' ready=True
[P2] framework expression: '抱抱抱'
[P4] say: 抱抱抱

[P2] cognitive heard: '小灯乖乖'
[P2] candidate: '抱抱抱' ready=False
```

第二条 `ready=False` 表示门控没有立即放行；后续 pending 与上一条候选相同，
P2 去重后没有再次发布。这不是“第二条也回了”，是门控/去重实际生效。

### 6.6 证明力

- **已证明**：输出不是输入原文；候选来自学习器/记忆/旧 cycle；
  门控能沉默/合并；P4 消费的是框架 ExitRequest。
- **未证明**：候选有语义理解、上下文推理或“她真的听懂了”。
  当前是 **token 采样级交互**，不是认知驱动表达。
- 输出内容质量由学习器和旧 cycle 的状态决定，不能夸大成语义能力。

### 6.7 shadow 与 output 的一致性契约

同一个 `on_text` 触发两条独立路径：

```text
shadow:  heard → TRANSFORM recode → trace（只记录）
output:  heard → candidate/memory/gate → OUTPUT language → P4
```

契约：

- shadow 与 output 使用不同 `CognitiveRuntime`/store，不共享 `InfoState`；
- shadow 只做诊断，不参与输出决定；
- output 读取 `DialogueMemory`/`CognitiveCycle` 候选，不读 shadow 的 transform 结果；
- 这是明确的迁移边界，不是同一状态的两个视图。

### 6.8 旧路径状态

- 旧 `CognitiveCycle.last_output` 仍存在，但不再直接发布 `l5.expression`；
- P2 从旧 cycle 取候选，再走新框架出口；
- P4 不再有旧 cycle 直接旁路。


## 7. 持久化与状态文件

| 路径 | 内容 |
|---|---|
| `data/state/l0.pkl` / `l1.pkl` / `l2.pkl` | P1 状态 |
| `data/state/l5.pkl` | L5 主状态 |
| `data/state/l5_runner.json` | 惊讶/状态场历史 |
| `data/state/cognitive_cycle.json` | 旧 cycle |
| `data/state/stage.json` | P3 阶段 |
| `data/state/dialogue_memory.json` | P2 回合记忆 |
| `data/state/dialogue_status.json` | P2 build/候选/门控/来源/错误/meta 实时状态|`data/state/dialogue_status.json` | P2 build/候选/门控/来源/错误/meta 实时状态 |
| `data/state/l6_gate.json` | 旧表达闸状态 |
| `data/journal/l5.wal` | L5 journal |
| `data/logs/*.heartbeat` | 进程心跳（工程标度） |
| `data/output/utterances-*.jsonl` | P4 实际输出 |
| `data/input/inbox.txt` | 外部输入通道 |
| `her.bundle` | 本体包（gitignore） |

`src/common/persist.py` 负责存档/恢复；`atomics.py` 负责原子替换；
`journal.py` 负责 WAL。`epoch.py` 保证单例租约；`coma.py` 处理停摆账本。

## 8. 运行与测试

```powershell
# 观察
.\.venv\Scripts\python.exe tools\show.py
# 心跳/连续性
.\.venv\Scripts\python.exe tools\health_check.py
.\.venv\Scripts\python.exe tools\continuity_audit.py
# 全量测试
.\.venv\Scripts\python.exe tools\run_suite.py
```

当前证据：

- 框架专项 **134** 用例；
- 全量 **148/148 个测试文件**（2026-12-10 最近一次完整运行；`run_suite.py` 按文件计数，不是按用例）；
- live：P2 `framework expression` → P4 `say` 已观察到；
- live 探针：5/5，端到端约 1.2–2.3s（报告：`data/exp/framework_live_probe_20261210T135036Z.json`）（inbox → P2 framework output；P4 五条 say 均到）；
- `test_no_senescence`：单独运行约 12s、5/5；全量曾超时。`run_suite.py`
  对每个测试用独立子进程，因此**不是测试间状态污染**；目前归类为
  **资源/时序不稳定（live 进程争用 CPU）**，不是“已修复”，仍需后续复现定位。

`test_no_senescence` 的复现/监控条件：

- 运行环境：P1/P2/P3/P4 活着，`run_suite.py` 把自身降到 BELOW_NORMAL，
  仅 `test_no_senescence.py` 子进程临时提到 NORMAL；
- 超时窗口：`SHIRO_SUITE_TIMEOUT`，默认 600s；
- 该测试本身：20,000 步、`rehearse_every=0`，单跑约 12s；
- 下次 timeout 时 `run_suite.py` 自动写
  `data/exp/suite_timeout_<test>_<utc>.json`，包含活跃 python 进程
  PID/父 PID/命令行、CPU 负载、线程/内存、CPU 核数和 `SHIRO_*` 环境变量。
- 该快照是诊断证据，不代表 timeout 已复现或已修复。

本轮新增覆盖可追溯：

- `test_framework_output_event_executes`：`OUTPUT language` 事件 → ExitRequest；
- `test_partial_commit_and_rollback_are_exclusive` 与 DAG 确定性测试：
  Composition 契约边界；
- `test_legacy_adapter` 4/4，覆盖 live 输出事件本身。

`ExternalCase.source_tier` 已实现：X1/X4 primary、SEP secondary、X3/X5 weak。

## 9. 明确边界

### 9.1 认知框架未闭合

1. **不是认知闭合。** 九类覆盖/事件穷尽/调度闭合都没有证明。
2. **不是 live 语义系统。** 当前输出是学习器 token 采样，不是理解或认知驱动表达。
3. **`semantic_verified=False`。** 矩阵是声明审计，不是验证。
4. **外部反例不是外部验证。** 5 条有来源，但分类是本框架假设。
5. **Composition 没有真并行。** DAG 节点串行调度。
6. **InternalClock 已接 P2 框架循环，但只产生 INTERNAL_TIME trace；L5 旧节拍没有接入。**
7. **调度闭合未成立。** 单次裁决 + clock 契约 ≠ 抢占/配额/取消/超时/饥饿。
8. **LLM 回流禁令没有可检查断言。** 架构上有单向边界，测试还没钉死。

### 9.2 全系统架构债（不是同一类缺口）

| 架构债 | 现状 | 影响 |
|---|---|---|
| L3 记忆 | `Stream` 已接 Consolidator/Recall/poll_heard；P3 未接 | 记忆在线接线，语义未证 |
| L4 驱动 | `Stream` 已用 Drive/Regulation；`L5Runner` 不完整 | 偏转/调节存在，动机竞争未证 |
| L2 在 P1 不在 P2 | 过渡期例外 | 层归属与总线映射不一致 |
| L8 身份 | `Stream` 已用 Identity；P3 未接 | 身份在线接线，连续性未证 |
| P3 只接 L7 | 阶段/稳态记录 | 生命周期不控制其他层（设计如此） |
| 旧 cycle 仍参与计算 | 不再直接发布表达 | 双轨迁移未完成 |
| InternalClock 已接 P2 框架循环 \| 有 live trace \| L5 旧节拍仍未接 |

这些是“存在但未接入”的系统债，不能拿来冒充框架闭合，也不能说成框架本身失败。


## 10. 文件地图

```text
src/runtime/process_1_fast.py   P1
src/runtime/process_2_mind.py   P2
src/runtime/process_3_life.py   P3
src/runtime/process_4_voice.py  P4
src/common/                    总线、类型、持久化、epoch、coma
src/L3_memory/                 记忆模块
src/L4_drive/                  驱动模块
src/L5_cognition/              旧认知 + 新框架
src/L6_expression/             编码/翻译/表达闸
src/L7_lifecycle/              生命周期
src/L8_identity/               身份
tests/                         契约/语义/live 支撑测试
tools/                         keeper、show、health、run_suite
docs/                          设计、审计、交接
```
