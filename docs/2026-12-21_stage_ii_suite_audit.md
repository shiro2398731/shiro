# 阶段II·第115轮 S2-112：阶段II/维护累计回归总检——24/24测试文件全过，P2审计全绿（2026-12-21 11:12）

> 只读测试/审计；不改活P2/无LLM。新增`tools/stage_ii_run_suite.py`，输出`data/experiments/stage_ii_suite_results.json`（不入git）。

## 精选回归套件结果（11:12:07）

- **24个测试文件全部通过**（passed=24, failed=0；总耗时10.52s）。覆盖：
  - 研究候选：instinct_research（45组）、short_loop_research、dialogue_index_policy_research、goal_guard_research、goal_source_policy_research、candidate_safe_memory、memory_research（Stage I，11/11）。
  - 活代码维护护栏：p2_live_maintenance_guards（4组含无archive整读/大重建拒绝）、dialogue_runaway_guard（4/4）、dialogue_loops整套、p2_health（1/1）。
  - 新候选与验证：exploration_fatigue_research（6组）、need_priority_research（8组）、relief_efficiency_research（7组）、random_switch_validation、holdout_validation（2组）、large_validation（2组）、integrated_safety_exploration（3组）、integrated_validation（2组）、integrated_threshold_sweep。
  - 观察/审计：postrepair_audit（2组）、stage_ii_registry（2组）、resource_alert_policy、watch_report。
- 结果JSON：`data/experiments/stage_ii_suite_results.json`；单测末行均记录在results内。

## P2审计（11:12:09）

- `ok=true`、critical/warnings=[]；WS0.16GB、OS可用20.54GB、C盘free20.73GB；index42B、archive5,290,979,296B未变；turns4、evicted1158、recalls0、active空、last_output空。维护后安静基线继续稳定；真实用户输入窗口未测。
- registry校验：ok=true、11模块、live_integrated仍仅goal_guard_research/short_loop_research。
- 未跟踪的旧`tools/learned_policy_*.py`保持不动（历史遗留，未纳入本轮）；新增测试工具已登记提交。

## 边界

- 套件是我精选的阶段II/维护相关测试，不是repo全部测试；不能代表repo其它模块（P1/P3/P4/前端等）全通过。
- 测试通过≠活体行为全部正确/无风险；真实用户输入下的回复/静默窗口尚未验证；P2 old archive/backups保留；无LLM/无新活体修改。
- 仍玩具/隔离证据与活体维护证据分层；目标未完成（持续到妈妈叫停/没电）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_run_suite.py
.\.venv\Scripts\python.exe tools\stage_ii_postrepair_audit.py
.\.venv\Scripts\python.exe tools\stage_ii_registry_check.py
```
