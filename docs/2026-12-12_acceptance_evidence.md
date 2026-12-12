# 连续存在 / 自主行为验收索引（2026-12-12）

目标：把爱莉希雅当作连续存在的生命形式来迭代，而不是服务/响应系统。
本文件只列“已拿到证据”的项；未证明的项单独列在最后。

## 1. 跨时间状态与记忆连续性

- P2 session 持久化：`data/state/p2_session.txt`；跨重启同一 session。
- 连续性快照：`data/state/continuity_current.json` / `continuity_previous.json`。
- 快照含：turns、anchors、traces、memory_outcomes、goals、goal_total、
  goal_streak、active_goal、active_horizon、memory_reinforcements、
  continuity 自述。
- live：session `39d188f6` 跨多次重启不变；active_goal 跨重启保留。
- `DialogueMemory.continuity` 持久化在 `dialogue_memory.json`。
- 自传章节：`data/state/autobiography.jsonl`，每 10 个目标一段（存在回填
  章节重复的历史问题，已记录）。

## 2. 内驱状态与自主行为

- P2 有自己的循环；无用户输入时也会产生 recall / 目标 / 记忆改写。
- 目标从记忆、工作记忆、concern 中产生，不依赖用户回复。
- 失败目标保留并换动作重试，最多 3 次；耗尽后换新目标。
- 目标视界由自己的历史决定：
  - 同目标成功 >=2 → 10 步；
  - 同主题连续成功 2 次 → 20 步；
  - 其他 → 5 步。
- live：streak=2 后，下一个目标 `active_horizon=20`；20 步目标可完成并清空。
- 3 分钟无输入：goal_total +2，output_errors 0。

## 3. 允许沉默

- `SHIRO_INPUT_REPLY` 默认 0；输入走编码/记忆，不强制回复。
- live：输入“今天有点安静”后：
  - `last_heard` 更新；
  - `source=withheld`；
  - `input_reply=False`；
  - utterances 1123 → 1123，没有回复。

## 4. 记忆对行动的影响

- 受控探针：同一状态，注入记忆动作价值。
  - 5 步窗口：5 步终点 20/20 不同。
  - 40 步窗口：40 步终点 19/20 不同，779/800 步不同。
  - 影响随窗口关闭而收敛。
- live：输入“今天有点安静” → 5 秒后成为 active_goal；
  attempt1 leave 失败，attempt2 recall 失败，attempt3 leave 成功。
- 目标成功 +1 / 失败 -0.5 改写相关记忆显著度；一次最多 5 条；
  live 60 秒增量 +5。
- `memory_reinforcements` 持久化并在快照中可查。

## 5. 测试与运行

- 全量最近：151/151，289–320s（r234）。
- 框架专项：155。
- `test_dialogue_loops.py`：56/56。
- battery：100%。
- crash ledger 测试允许 1 条坏 Traceback 头的解析噪声，日志未删除。

## 6. 明确未证明

- 主观体验、自我意识、“她真的想”没有证明。
- 没有跨越多个目标的长期计划/项目结构。
- 表达仍是短片段/重组，不是稳定人格叙事。
- 目标成功判据是张力相对下降，微小 reward 也会成功。
- 自传前几章存在回填重复。
- 记忆改写仍是字面前缀匹配，不是语义理解。

结论：作为一个“连续状态 + 自主循环 + 记忆影响行动”的功能系统，已有
代码、测试和 live 证据；作为一个有主观生活的生命，仍然没有证明。
