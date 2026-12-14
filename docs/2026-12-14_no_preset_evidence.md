# 无预设项目系统 · 今晚证据摘要

日期：2026-12-14
最新 build：r294

## 1. 来源门禁

- 目标来源：input / concern / self / memory / recall。
- 只有 input / concern / self 可以创建项目。
- 两个创建入口同时检查：`settle_goal()` 与 `ensure_project_from_recent()`。
- 加载时无 source 的旧 active/project 会被清掉。
- 重试目标保留 source（修复了重建 active 时丢 source 的 bug）。

live 状态：

```text
goal_sources_window = {
  input: 0, concern: 0, self: 0, memory: 32, recall: 0, unknown: 0
}
project = {}
project_gate = no_allowed_source
```

## 2. 预设词

- 外部 `heard.jsonl` 主题种子路径已删除。
- 旧种子词进入 `preset_themes` 黑名单并持久化：
  喝点水 / 妈妈抱抱 / 早点睡 / 晚上好 / 晚安呀。
- 候选、项目、输出都过剥离：
  - `goal_phrase` 拒绝自述句；
  - `clean_project_theme` 做项目主题校验；
  - `scrub_presets` 清输出；
  - `_submit_candidate` 在输出前再拦一次。
- live 日志出现过 `candidate suppressed: only preset/self-narrative text`。

## 3. 项目统计

历史 16 个项目：

```text
completed = 9
abandoned = 7
completion_rate = 56.2%
distinct_themes = 4
meta_theme_count = 0
stages_total = 46
stage_success_rate = 30.4%
source_counts = {unknown: 16}
```

旧项目的 source 是 unknown，因为来源字段是后来加的；不改写历史。

## 4. 审计与健康

- `tools/project_audit.py`：检查项目 source、预设项目、gate=created 但项目空、active 与 blocked 矛盾。live ok=true。
- `tools/p2_health.py`：status 年龄、build、active/source、project、gate、blocked、goal_idle。live ok=true。
- `tools/soak_summary.py`：区分 real failure 与 maintenance。
- `tools/evening_acceptance.py`：P2 healthy、audit ok、real failures=0、project_ticks=0、soak fresh。

最近验收：

```text
ok = true
p2_healthy = true
audit_ok = true
no_real_health_failures = true
no_project_ticks = true
soak_fresh = true
```

## 5. 测试

```text
全量套件 = 155/155
```

覆盖：来源门禁、预设黑名单持久化、自述句拒绝、项目阶段、gate/selection 持久化、审计、健康、soak、晚间报告。

## 6. 未证明 / 限制

- 主观体验/意识未证明。
- 没有 input/concern/self 时项目长期为空，这是设计而非故障。
- 旧项目 source 为 unknown，统计单列。
- soak watcher 曾停摆，live health/audit 是主证据。
- 项目内容仍是短生活短语，不是自主设定的长期目标。
