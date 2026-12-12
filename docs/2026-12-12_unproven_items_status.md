# 未证明项 → 可验证能力（2026-12-12）

## 1. 跨多个目标的长期项目

- `DialogueMemory.project` / `project_history`，持久化、进快照/status/自传。
- 最近 5 个目标中同主题成功 >=2 时创建；相关目标选择 +1.0、视界 20。
- 3 次成功完成；3 次失败放弃。
- 单元：创建 / 完成 / 放弃 / 从最近成功迁移，全部通过。
- live：第一个项目 goals=4 successes=1 failures=3 → abandoned；随后创建新项目。
- 修过 bug：项目刚结束同一目标立刻重建。

## 2. 更稳定的表达与自述

- `self_narrative()`：项目 → “我在把X做成”；当前目标 → “我正在做X”；
  最近成功 → “我刚做成了X”。
- 项目创建/完成/放弃时直接发布 `self_narrative`（无 turn 标签，避免 P4
  把 t0 当 stale）。
- live utterance 已出现：`我在把记住我们的约定做成`。
- 单元：状态派生自述通过。

## 3. 目标成功判据与语义化记忆反馈

- 成功从 `reward > 0` 改为 `reward >= 0.005`；微小正向不再算成功。
- 记忆反馈从字面前缀改为字符二元组 Jaccard，>=0.30，取最相关前 5。
- 单元：微小 reward 失败；`今天有点安静` 不会改写 `今天吃了饭`。

## 4. 自传回填重复

- 迁移：保留 chapter 1，移除重复 chapter 2–3。
- 备份：`data/state/autobiography.pre_repair.jsonl`。
- 审计：`data/state/autobiography_repairs.jsonl`。
- 章号推进改为最大章号，避免缺口导致重复写章。
- 单元：去重保留第一份。

## 测试

- 全量最近：152/152，293s（r240 之后）。
- `test_dialogue_loops.py`：63/63。
- `test_autobiography_repair.py`：1/1。
- 最新 build：r243。

## 仍未证明

- 主观意识/体验；“稳定自述”是状态派生句，不是主观叙事。
- 项目内容仍是记忆短语，不是自主设定的项目目标。
- 成功阈值固定 0.5%，不是自适应。
- 语义匹配是字面二元组，不是语义理解。
