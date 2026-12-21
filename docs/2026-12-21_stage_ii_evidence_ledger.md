# 阶段II·第141轮 S2-138：阶段II证据台账——5条fresh100方向复现、2条混合/受限、2条工程验证；线索清楚分层（2026-12-21 11:45）

> 只读证据登记/校验；不改活P2/无LLM。新增`docs/stage_ii_evidence_ledger.json`、`tools/stage_ii_evidence_ledger_check.py`、`tests/test_stage_ii_evidence_ledger.py`（2组全过）。

## 台账校验结果

- `ok=true`、entries=9、errors=[]；每个module/test/doc路径存在；scope与registry live状态一致。
- 状态分布：
  - **fresh100_replicated（5条，合成玩具）**：exploration_fatigue_dual_gate、need_priority_urgency、relief_staleness_window、integrated_adaptive_caution、secure_base_care_exploration_effect。
  - **mixed_or_limited（2条，合成玩具）**：care_seeking_trust_memory、secure_base_trust_policy_variants。
  - **engineering_verified（2条，活代码维护）**：short_loop_and_autonomy_guards_live、goal_guard_and_relocation_live。
- live_integrated只有`goal_guard_research`、`short_loop_research`（与candidate registry一致）；其余均为isolated_toy。反例测试确认：未知状态、缺失文档、把隔离候选谎标live都会被抓到。

## 各线最终证据状态（要点）

| 线 | 状态 | 可说的（仅限玩具/工程范围） | 不能说的/边界 |
|---|---|---|---|
| 疲劳×好奇饱足双门 | fresh100复现 | 100新seed：双门低能步更少/无崩 vs 单门 | 合成环境，不代表她的真实疲劳/好奇 |
| 紧迫度需求仲裁 | fresh100复现 | urgency/adaptive_ratio降张力/未满足，带small低能代价 | cheap+rest组合seed敏感/不稳健；不能称人欲机制 |
| 缓解效率滑窗+陈旧bonus | fresh100复现 | 两向反转与随机切换选对更多；随机切换仍有~33%错选、更多尝试/张力取舍 | 未接活；不是内驱/情绪证据 |
| 整合安全×疲劳自适应谨慎 | fresh100复现 | 伤害驱动谨慎三危险度大降高F/伤害/unmet；低危新奇小损、中高危反升；恢复decay有取舍/悬崖；growA偏保护折中 | 手选参数/0–1状态/独立伯努利；谨慎粘滞、decay非普适；未接活 |
| 求助信任/窗口记忆 | 混合/受限 | 窗口比全历史更快向下/向上适应；K2向上强但稳态吵；dual_t2≈window4、dual_window太跳、折扣Beta混合 | 无单一策略解决稳态vs切换；不能诊断她依恋/对妈妈回应 |
| 安全基地照看×探索 | fresh100复现 | 可靠照看下求助释放能量/新奇；中威胁强、低威胁地板、高威胁信任噪声代价 | 构造玩具、草稿调过；非她本人安全基地/探索证据 |
| 安全基地信任策略变体 | 混合/受限 | dual/window/decay取舍；大窗口利稳态、小窗口利向下；40seed赢家被100seed推翻部分 | 无统一最优；动态策略未解；未接活 |
| short_loop/自主/目标守卫 | 工程验证 | 活P2维护修复/静默/自动输出闸/无整读archive；审计ok、套件通过 | 工程修复≠StageII内驱成功；真实用户输入窗口未测 |
| goal_guard文本过滤/目标回退禁用 | 工程验证 | 活archive过滤+memory goal fallback禁用+recall起goal移除 | 不是本能候选；不保证所有风险/未来输入正常 |

## 意义/下一步

- 这张台账把“复现过的合成方向”“混合受限”“真正上线的工程修复”分开；后续每轮新发现应更新台账并保留不稳健/负结果，不把单次40seed或小样本漂移当结论。
- 仍缺：真实用户输入下的P2回复/静默窗口验证；玩具到活体的任何迁移评估（当前无）；对“表达由身体状态产生”而非语言回声的活体证据（目前只有工程闸/玩具动作，不是活P2内驱证据）。目标继续到妈妈叫停/没电。

## 边界

- fresh100复现≠真实有效/可部署；所有研究是合成玩具；未接活P2（除已登记的工程守卫）；无LLM参与认知；未扩展前端/任务头；archive/备份保留；真实用户输入窗口未测。

## P2审计（11:44:55）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.89GB、C盘free20.15GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线持续稳定；真实用户输入窗口未测。
- push恢复：`07b8fef..fd24358`，积压S2-136/137提交已上远端；本轮S2-138随后提交/push。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
