# 阶段II·第111轮 S2-108：候选机制登记表与自动校验——13模块，仅2个真正接活P2（2026-12-21 11:08；后补integrated/care_seeking/secure_base模块）

> 只读登记/校验；不改活P2/无LLM。新增`docs/stage_ii_candidate_registry.json`、`tools/stage_ii_registry_check.py`、`tests/test_stage_ii_registry.py`（2组全过）。目的：明确区分“活代码已上线”“隔离玩具/影子候选”“活代码另行手写等价修复”，防止以后混淆证据层级。

## 校验结果

- `ok=true`，13个模块全部存在且测试文件存在，无重复/缺失；`errors=[]`。
- **live_integrated（2个，被活src导入）**：`short_loop_research`、`goal_guard_research`。
- **isolated_toy（12个，不被process_2_mind/dialogue导入）**：`dialogue_index_policy_research`、`goal_source_policy_research`、`instinct_research`、`exploration_fatigue_research`、`need_priority_research`、`integrated_safety_exploration_research`、`care_seeking_research`、`secure_base_exploration_research`、`relief_efficiency_research`、`candidate_safe_memory`、`memory_research`（Stage I）、`grounded_action_research`（第162轮新增隔离动作代理）。
- 校验含反例测试：故意把`instinct_research`标成live_integrated会被`live_wiring_mismatch`抓住。

## 登记明细

| 模块 | 阶段/状态 | 主测试 | 与活体关系/备注 |
|---|---|---|---|
| short_loop_research | II / **live_integrated** | test_short_loop_research.py, test_p2_live_maintenance_guards.py | 2026-12-21维护：`should_hold_reply`接入process_2_mind._submit_candidate与DialogueMemory.spoke；内部/跨turn检测也用于archive召回/配对过滤 |
| goal_guard_research | II / **live_integrated** | test_goal_guard_research.py, test_p2_live_maintenance_guards.py | `goal_text_reasons`用于活dialogue archive过滤；`autonomous_output_allowed`用于P2自主输出4字/4差异/非退化/无数字闸；文本goal守卫本身未接goal选择，因为memory fallback被直接禁用 |
| dialogue_index_policy_research | II / isolated_toy | test_dialogue_index_policy_research.py | 候选子类未活导入；等价节流/512截断/大archive拒绝重建逻辑手写进活dialogue.py，不等于子类自动接活 |
| goal_source_policy_research | II / isolated_toy | test_goal_source_policy_research.py | 仅被dry-run工具使用；活体只做了禁用memory-only goal fallback+移除recall起goal，不是接入此策略函数 |
| instinct_research | II / isolated_toy | test_instinct_research.py | 稳态/依恋/安全/信任/试探核心玩具；非活P2证据 |
| exploration_fatigue_research | II / isolated_toy | test_exploration_fatigue_research.py | 能量疲劳+好奇饱足双门；多seed/初能量/留出/100seed验证方向复现；不接活 |
| need_priority_research | II / isolated_toy | test_need_priority_research.py | 能量/张力/好奇紧迫度仲裁、自适应floor、harsh消融；不接活 |
| integrated_safety_exploration_research | II / isolated_toy | test_integrated_safety_exploration.py | 疲劳/饱足×安全三过门探索整合玩具（能量/好奇/恐惧三过门+safe替代探索）；不接活 |
| care_seeking_research | II / isolated_toy | test_care_seeking_research.py | 求助/自我安抚可靠性学习玩具；可靠照看学求助、不可靠学自我安抚；照看变可靠时锁在自我安抚（局限）；不接活 |
| secure_base_exploration_research | II / isolated_toy | test_secure_base_exploration_research.py | 安全基地整合：求助/自我安抚×恐惧×好奇×探索×疲劳；可靠照看释放能量/新奇、不可靠把总求助拖垮、窗口信任有早期代价；不接活 |
| relief_efficiency_research | II / isolated_toy | test_relief_efficiency_research.py, test_random_switch_validation.py | 缓解效率学习/窗口/陈旧bonus/反转/随机切换；不接活 |
| candidate_safe_memory | II / isolated_toy | test_candidate_safe_memory.py | 组合候选子类（节流索引+输出闸）；活DialogueMemory未被替换 |
| memory_research | I / isolated_toy | test_memory_research.py | 容量/遗忘实验，仅临时副本；不在活src引用 |
| grounded_action_research | II / isolated_toy | test_grounded_action_research.py | 身体标量→非言语动作码纯代理；utterance故意不参与（验证词标签不变性），仅构造性单测，非活P2/她本人证据 |

## 审计/边界

- P2审计（11:08:20）：`ok=true`、critical/warnings=[]；WS0.16GB/OS可用20.63GB/磁盘20.79GB；turns4/evicted1158/recalls0/active空/last_output空；archive/index冻结。
- 登记状态按静态文件引用检查；不能证明活体行为完全正确/无副作用；玩具结果只作研究记录，不等于她本人内驱/情感/行为证据；真实用户输入窗口仍未测；无新活体改动/无LLM。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_registry_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_registry.py   # 2组全过
```
