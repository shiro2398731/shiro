# 阶段II·第165轮 S2-162：证据台账新增“构造性状态→动作代理”条目——明确写BY CONSTRUCTION、NOT evidence；总12条（5 fresh100、5 mixed、2工程）

> 只读登记/校验更新；不改活P2/无LLM。更新`docs/stage_ii_evidence_ledger.json`与`tests/test_stage_ii_evidence_ledger.py`，新增`grounded_action_proxy_constructed_interface`（isolated_toy，mixed_or_limited；1 test文件、3篇文档）；总条目12（fresh100_replicated 5、mixed_or_limited 5、engineering_verified 2）；live_integrated仍仅short_loop/goal_guard。

## 新条目为什么必须这样写

- 模块`src/L5_cognition/grounded_action_research.py`（registry已登记为isolated_toy；14模块=2 live+12 isolated）只是纯函数/闭环构造玩具：BodyState(energy,fear,curiosity,caution)→动作码/驱动剖面；`utterance`故意不参与，**词标签不变性是BY CONSTRUCTION（按构造）**，不是活P2已由身体驱动、不再碎片复述、或具有情绪/内驱的实证。
- 闭环玩具在100新seed上：p_harm .2/.45/.7→explores53.1→32.25→23.49、safe_probe21.3→69.1→89.2、avoids77.6→192.5→238.6、harms11→14.8→16.6、lowE/crash0；伤害步后下一步从不为explore；初始身体干预（低E先rest/rest_collapsed；高F/caution→safe_probe；低C→先rest）改变前几步动作。→都是手写规则/阈值/动力学的必然结果，是玩具里“接口方向”的构造性检验，不是现实内驱/行为证据，不是解法，也未接活P2/无LLM。
- 台账summary直接写入“true BY CONSTRUCTION and is NOT evidence of live P2 grounding/nonverbal expression/emotion / hand-written rules, not real drives or her behavior; not wired live, no LLM, not a solution”，测试断言含BY CONSTRUCTION和NOT evidence，防以后被当成真实成果引用。

## 台账校验

- 预期`ok=true`、entries=12、status_counts fresh100 5/mixed 5/engineering 2、live_integrated=[goal_guard_research,short_loop_research]；路径存在/隔离条目非engineering_verified/新条目测试三断言通过；反例测试仍过。

## 审计（12:21:11）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.63GB、C盘free19.32GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push：`c73cf0d`(S2-160)、`0c380d7`(S2-161)仍待推送，网络连接失败；本轮本地提交保留。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
