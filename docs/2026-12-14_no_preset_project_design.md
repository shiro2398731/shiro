# 无预设项目系统设计（2026-12-14）

## 目标

项目主题只能来自本次运行中真实产生的内容，不从外部词表或旧记忆短语硬凑。
没有合法来源时，允许项目长期为空。

## 来源

每个目标在 `start_goal` 时记录 `source`：

```text
input   妈妈这次说的话
concern 她自己的未解决关切
self    当前项目延续
memory  记忆池里选出的短语
recall  内部召回
```

只有 `input / concern / self` 可以创建项目。

## 项目门禁

`DialogueMemory.ensure_project_from_recent()` 和 `settle_goal()` 两处都检查来源。

项目创建需要：

- 至少 3 次同主题尝试；
- 主题不是预设词；
- 主题通过 `clean_project_theme`（两字起、非问句、非自述句）；
- 不是上一个项目主题。

拒绝时写 `project_gate`：

```json
{"reason": "no_allowed_source", "blocked": {"source": 20}}
```

## 预设词

`preset_themes` 记录已知外部种子和自述词，持久化到 `dialogue_memory.json`。
它同时用于：

- 禁止目标候选；
- 禁止项目主题；
- 输出前剥离（`scrub_presets` / `_submit_candidate`）。

## 统计

```text
tools/project_stats.py     历史项目完成率、主题、阶段
tools/goal_sources.py      最近 50 个目标的来源分布
tools/project_audit.py     项目/来源/门禁一致性
tools/p2_health.py         状态新鲜度、active/source/gate/blocked
tools/soak_summary.py      长跑采样、维护/真实故障拆分
tools/evening_acceptance.py 五项验收
```

## 当前 live 状态（2026-12-14 18:16）

```text
build = r294
project = {}
active = 记住约定 (source=memory)
gate = no_allowed_source
0 real health failures
0 project ticks
```

项目为空是规则生效，不是漏建。

## 未证明 / 未完成

- 主观体验/意识未证明。
- 没有 input/concern/self 时，系统会长期没有项目；这是有意设计，不是 bug。
- 旧项目历史里的 source 为 unknown，统计中单列。
- 项目内容仍是短生活短语，不是自主设定的长期目标。
