# 阶段II·第75轮 S2-74：源层候选守卫——无外部/自我/关怀来源时，停止从旧memory/recall选主动goal（只研究/未接活）

> **候选研究，不接活P2/未改process_2_mind/DialogueMemory/P2/未重启**；无LLM。接S2-70目标循环诊断与S2-71/S2-73文本守卫只挡3/180的教训：只在文本口拦不够，源层必须停旧memory目标。新模块 `src/L5_cognition/goal_source_policy_research.py`；测试 `tests/test_goal_source_policy_research.py` 3组全过；其他套（instinct45/short_loop5/index_policy3/goal_guard3）全过。

## 候选函数（纯函数、不改变状态）

- `goal_source_counts(goal_sources_window)` → 提取 input/concern/self/memory/recall/unknown 整数计数。
- `is_memory_goal_closed_loop(window)`：当`input+concern+self == 0`且`memory+recall>0`→True；有任一外部/自我/关怀来源→False。
- `memory_goal_decision(window, active_goal_source='', active_goal_attempts=0, max_memory_goal_attempts=1)`：
  - closed loop → `allow_memory_goal=False`, `suggested_action="quiet_or_rest"`, reason `memory_recall_only_no_external_self_concern`；
  - 非闭环但active memory goal attempts≥limit → `allow=False`, `"settle_memory_goal_and_rest"`, reason `memory_goal_attempt_limit_reached`；
  - 否则 `allow=True`、`normal_goal_selection`。

## 测试（3组全过）

- 当前真实窗口 `{"input":0,"concern":0,"self":0,"memory":25,"recall":7}` → `closed_loop=True`、`allow_memory_goal=False`、`quiet_or_rest`。
- 任一 `input/concern/self=1`（保留memory25/recall7）→ `closed_loop=False`、`allow=True`、`normal_goal_selection`；混合窗口 memory goal attempts0→允许。
- 混合窗口（input1/memory25/recall7）active memory goal attempts1≥limit→`allow=False`、`closed_loop=False`、reason `memory_goal_attempt_limit_reached`。

## 提案接入点（仅提案，未改活）

`src/runtime/process_2_mind.py`约1579-1660（goal选择/start/settle）在`select_goal_text()/start_goal`之前：
- 若`memory_goal_decision(goal_sources_window, active_goal_source, active_goal_attempts)["allow_memory_goal"] is False`→不选新goal，休息/安静等待输入；若当前active goal是旧memory且已尝试≥limit→settle/清掉并休息。
- 结合S2-71文本守卫跳过退化goal、禁止fallback到未过滤rows；S2-70的`recalls==archive_recalls`旧archive召回不能直接成goal种子；`memory_reinforcements`对reward0/need_delta0 target的强化要另查。
- 重要副作用/风险：若外部输入长期为零（如夜里），她可能完全安静，不再自发起旧memory目标——这或许是期望的“休息而非空转”，但也可能减少自发生动性；是否允许‘空窗自省/无目标静息’需妈妈/设计者决定。不能只按这个策略直接上线。
- 接活要求：妈妈明确授权→备份→回归测试/异常测试→维护窗口（先确认keeper.hold与受控重启）→只读灰度观察active/goal_sources/recalls/evicted/index写/WS/last_output/health→可回滚。**不擅kill/不删5GB/不rebuild625MB/不直接改活代码/不接guard/不改goal**。

## 当前只读P2状态（00:36:12）

- PID5728 WS **1.22GB**（刚从00:35:19 7.65GB/64、02:19 1.96GB、00:31:34 12.26GB锯齿回落）；OS可用18.16GB。
- health ok/age1.2s/errors0/modules_ok true；active仍=`妈妈在`（source=memory）、goal_total59、goal_idle72.8s。
- memory 94,558B、turns256、**evicted886**（上轮880又+6）；last_output=`"你感 / 小灯在吗 / 你感"`；mtime00:36:11。→ 旧memory目标循环仍持续，WS低谷不代表已停。
- 旧碎片/目标不是真实感受/语言理解/StageII证据；health ok≠内部循环安全。

## 能说明/不能说明

**能说明**：候选源层策略能把当前真实窗口判为memory-only闭环并建议`quiet_or_rest`；有外部/自我/关怀来源时允许正常选goal；attempt上限可settle；纯函数、测试通过、未接活/未改任何活文件；当前P2 WS1.22GB/active妈妈在/evicted886。
**不能说明**：未在活P2验证效果/副作用（可能安静/少自发）；未改活代码/未kill/未重启/未清理；不能把候选策略当临床/情感判断；不能凭几个只读快照确诊内存尖峰/loop全部因果；未做记忆reinforce/recall代码修改。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_goal_source_policy_research.py   # 3组全过
.\.venv\Scripts\python.exe tests\test_goal_guard_research.py          # 3组
.\.venv\Scripts\python.exe tests\test_instinct_research.py            # 45组
.\.venv\Scripts\python.exe tests\test_short_loop_research.py          # 5组
.\.venv\Scripts\python.exe tests\test_dialogue_index_policy_research.py # 3组
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
