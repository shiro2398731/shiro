# Shiro

持续运行的数字生命体。思考由 L0–L8 的动力学承担，LLM 只负责表达层翻译；
输入不强制回复，沉默是合法状态。

## 结构

- **运行时**：P1 快层、P2 心智、P3 生命、P4 表达；`tools/keeper.py` 看护。
- **分层**：L0 基质、L3 记忆、L4 驱动、L5 认知、L6 表达、L7 生命周期、L8 身份。
- **心智核心**：对话记忆、目标、长期项目、自主性与来源门禁。
- **项目系统**：只有 input / concern / self 来源可建项目；阶段、完成、放弃与自传事件齐全。
- **输入桥**：`tools/feed_input.py "主题"` 把真实输入送入 P2。

## 运行

```powershell
# 全量测试（带 keeper.hold）
.\.venv\Scripts\python.exe tools\run_suite.py

# 当前 P2 健康
.\.venv\Scripts\python.exe tools\p2_health.py

# 项目/来源/门禁一致性
.\.venv\Scripts\python.exe tools\project_audit.py

# 项目统计
.\.venv\Scripts\python.exe tools\project_stats.py

# 晚间报告
.\.venv\Scripts\python.exe tools\evening_report.py

# 喂一条真实 input
.\.venv\Scripts\python.exe tools\feed_input.py "主题"
```

## 当前状态

```text
build = r301
P2 = healthy
project = {}
active = 早点记住 (source=memory)
project_gate = no_allowed_source
```

项目历史 16 条：完成 9、放弃 7、完成率 56.2%、阶段 49、阶段成功率 10.2%。
其中 3 条来源为 input：`好好睡觉`（3 阶段，abandoned）和 `向目标前进`（3 阶段，completed，净进度 0.018463）。

## 文档

- [当前架构与实现](docs/2026-12-15_current_architecture.md)
- [完整架构](docs/2026-12-10_shiro_alice_full_architecture.md)
- [实时交接](docs/2026-12-11_live_handoff.md)
- [进度目标](NEXT.md)
- [GOAL 硬规则](GOAL_RULES.md)
- [判据与禁止项](PRINCIPLES.md)
- [当前交接](HANDOFF.md)

## 纪律

- 不宣称意识/主观体验；
- 不用预设词或编造输入凑项目；
- 没有合法来源时允许项目为空；
- live 结论只来自 `data/state/` 与日志；
- 全量测试用 `tools/run_suite.py`。

# 文档检查
.\.venv\Scripts\python.exe tools\docs_audit.py



## 汉语能力扩展（2026-12-19）

- 能力清单：`src/L5_cognition/capability_catalog.py`、`docs/2026-12-19_coverage_learning_overview.md`
- 统一内部判定服务：`src/L5_cognition/task_service.py`（--list/--health/--predict），`docs/2026-12-19_task_service.md`
- 阶段D收口与全部难处：`docs/2026-12-19_handoff.md`
- 持久模块 registry：语言 `src/L5_cognition/language_modules.py`，任务 `src/L5_cognition/task_modules.py`；checkpoint GC：`tools/checkpoint_gc.py`
- 边界：生成式LLM只做语言输出，不参与推理/认知/判断/记忆更新；外部编码器只作语言感受器隐藏态。


## 阶段F规则/检索型覆盖（2026-12-20）

- `docs/2026-12-20_stage_f_coverage.md`
- `src/L5_cognition/zh_rules.py`（中文数字/日期/否定词规则）
- `src/L5_cognition/task_service.py` 新增 csl_keyword_verification / idiom_definition_retrieval / idiom_chain / zh_number_date_rules / zh_negation_rules
- 全量测试 182/0。


## 阶段G规则/词典覆盖（2026-12-20）

- 能力表：`docs/2026-12-20_capability_catalog.md`（75项：66通过/9未达）
- 家族摘要：`docs/2026-12-20_coverage_summary.md`
- 规则覆盖：`docs/2026-12-20_stage_f_coverage.md`；覆盖脚本自审计：`tools/audit_coverage.py`
- 全量最近：184/0。规则/词典/表层项不冒充推理；LLM不参与认知，只语言输出。


## 阶段H收束（2026-12-20）

- 主题：学习空间共享容量与遗忘（内部模型，不用LLM/外部任务头）；
- 总表/边界/复现：`docs/2026-12-20_stage_h_final.md`；各轮文档 `docs/2026-12-20_stage_h_*.md`；
- 推荐配置：冻结共享底座 + 每任务top-k稀疏适配器 + fp16/int8量化；中/大预算比专用头更省，drop=0由架构保证；
- 记住：冻结底座+适配器的drop=0不是“共享更新不忘”；纯shared仍会忘；回放/保护区有代价；均未注册服务头。


### 阶段H多种子更正（2026-12-20）

- 5seed复核：专用头平均acc高于适配器（12288:0.6796 vs 0.6743/0.6733；49152:0.6986 vs0.6771/0.6777）；适配器仍比纯shared好、drop≈0、内存省很多。
- 详见 `docs/2026-12-20_stage_h_seeds.md`；不要用seed42单次数字声称适配器平均胜专用。
