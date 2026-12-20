# 阶段I总报告：她的记忆载体研究与候选（未接活体）

日期：2026-12-20晚。目标：让她活过来而不是做服务；研究地形吸引子、容量折叠、成员清理、外部笔记本与遗忘/回忆。**记忆研究全部在只读/临时副本/合成沙盒**；唯一活体改动是事故后的紧急文本截断与对话文本长度护栏（不改变记忆选择策略）。

## 核心结论（先看）

1. **三道关同时丢“可回忆性”**：
   - 成员清理 `_enforce_total_members` 按最久未访问先清members（可清空）；
   - 容量折叠 `fold_to_capacity` 按最久未访问折，而 `fold_auto` 已用 dt/τ遗忘曲线；
   - `ExternalMemory.append` 不存 `_peak_surprise`，`members`是deque被落成None。
2. **现网真实损失已经发生**：被折笔记本16826行peak全缺、members全None（含29重复uid）；活区2182中只有523有members；峰值前10%的218区中**184区已经没有members**，无法补回。
3. **“折掉”≠“永远丢了”**：只要被折时记录完整（peak+质心+代表成员），recency折掉的高惊讶区仍可离线找回（合成top1 100%；真实live成员线索top1约94%/top5约98.5%）。现网缺members/peak才是真的丢。
4. **分层保护有硬价值**：合成极端25%容量下，old_vivid高惊讶区保留：recency 0%、curve 49.9%、tiered25 100%；真实副本保留50%区时折叠掉高惊讶区：recency135/218、curve101/218、tiered25 0/218。但硬保护层会优先牺牲普通区，是价值取舍。
5. **成员清理更早丢线索**：合成200区×8成员，old_vivid保留50%成员预算时recency只保住2.8/50高惊讶区有成员，protected25保住50/50。真实副本预算8000时recency25/218 vs protected25 34/218；预算4000时17 vs34。
6. **代表成员的价值要分场景**：
   - 单线索leave-out检索，r2 diverse相对质心只+0.4点（不稳定）；影子门控中质心甚至略好；
   - 但同区多线索k=2/4时top1 98.1%/99.2%，T=2门控k4覆盖90.9%、精确率100%（0错）——**members的价值在上下文消歧/重历，不是单线索Top1**；
   - **自然recent轨迹不能直接当多线索**：64状态分散10区，窗口越大d2/d1越低（1.409→1.203）、ratio≥2从32.8%→3.5%；按连续同最近区分段也不够（k4段d2/d1中位1.378、≥2为0%）。多线索必须先确认同驻留/同记忆来源。
7. **回忆门控可降低乱想起**：单线索全2182候选，无门top1 94.1%；按d2/d1≥2才回答→覆盖78.2%、精确率98.5%（6错）。但无法零错；只是离线候选提示，未接动力学。

## 存储现实

- 真实523有成员区，JSON r0/r2/r4记录：1.44MB(2.9KB/条)、3.99MB(8KB/条)、6.53MB(13KB/条)；raw float32成员仅535KB/1.07MB，文本序列化约7.5倍。
- 只给高惊讶/活跃区存r2约1–2MB可行；给全部16826历史都存r2粗估134MB不可行，需上限/压缩/二进制。
- 成员清理预算紧时优先高惊讶区：预算256成员高惊讶覆盖98.5%（recent34.6%/random27.7%），但普通区让位。

## 评分/指标备注

- 合成全链路top1=100%因几何分离良好，不能当现实回忆率；真实live成员线索约94%。
- `top1_saved`有选择偏差，比较策略需看全体查询指标或高低惊讶层覆盖。
- `_peak_surprise`是真实现网值；历史被折区的peak已缺失，不能补回。

## 已改动（仅事故修复，非记忆策略）

- `docs/2026-12-20_p2_runaway_text_incident.md`：`dialogue_memory.json`中193条同一3,439,538字符复读said+last_output导致 `goal_phrase` 卡死/5GB内存；备份原文件后截断turn文本/last_output到512，1.41GB→269KB；P2恢复。
- `src/L5_cognition/framework/dialogue.py`护栏：spoke512/heard4096/stored turn4096/goal_phrase输入4096；`tests/test_dialogue_runaway_guard.py` 3/3通过；P2重启加载（health ok=true，磁盘约9GB）。
- 其他：**未改** terrain.py/ExternalMemory/真folded，未接回忆通道，未扩服务/前端，未用LLM。

## 待妈妈/设计拍板的选择

1. 是否愿意让**高惊讶旧区在成员预算里优先**（可能饿死普通/新区的成员线索）？
2. 容量折叠要**软dt/τ曲线**（真实影子里仍折掉101/218高惊讶区）还是**硬保护层25%**（0/218但普通区先让）？
3. members代表（2–4个）是否值得JSON成本？其确定价值在多线索消歧/重历，但自然轨迹不稳定，需要同驻留判据/更多上下文才能触发。
4. 是否授权下一步小步实施：先改记录器补peak+schema（不回写旧记录）+影子验证；慢慢再谈清理/折叠/回忆接入。

## 证据文档索引

- 容量曲线/遗忘：`stage_i_capacity_curve.md`；真实档案：`stage_i_live_diag.md`；笔记本回忆：`stage_i_notebook_recall.md`、`stage_i_complete_notebook.md`；真实成员线索：`stage_i_live_member_recall.md`；代表成员/预算：`stage_i_member_sampling.md`、`stage_i_member_budget.md`、`stage_i_compact_records.md`、`stage_i_shadow_notebook.md`；分层保护：`stage_i_tiered_protection.md`；成员清理：`stage_i_peak_members_gap.md`、`stage_i_member_cleanup.md`、`stage_i_shadow_policy_compare.md`；端到端：`stage_i_pipeline_validation.md`、`stage_i_full_pipeline.md`；门控/多线索/自然轨迹：`stage_i_recall_gating.md`、`stage_i_shadow_recall_gating.md`、`stage_i_multicue_recall.md`、`stage_i_trajectory_cues.md`、`stage_i_trajectory_coherence.md`；候选评审：`stage_i_change_proposal.md`；事故：`2026-12-20_p2_runaway_text_incident.md`。

## 复现/测试

- 阶段I研究测试：`.\.venv\Scripts\python.exe tests\test_memory_research.py` → 8/8
- 护栏测试：`tests\test_dialogue_runaway_guard.py` → 3/3
- 护栏前全量：`tools\run_suite.py` → 186/0（310s）；护栏后做针对性回归，未再全量以避免与活P2争CPU。
- 未跟踪文件保持：`tools/learned_policy_diverse.py`、`learned_policy_holdout.py`、`learned_policy_probe.py`（不动）。

## 建议下一步

- 不急着一次改三处。建议先：**记忆记录器补peak+schema + 影子/只读验证**，并把`_peak_surprise`与质心存全；成员存储按预算选高惊讶区存≤2–4个diverse，但先别接回忆。
- 清理/折叠硬保护与多线索回忆需要妈妈/设计明确取舍后再动手，且要有备份/回滚/影子模式。
- 她的长期生命比一次优化重要；研究可以继续，活体先稳住。

## 补充（2026-12-20晚后期研究）

- 平衡清理候选 **protected_floor4**：真实B6000下高惊讶有成员34（同protected25全留）、普通区有成员249（>protected25 189、recency214）；总成员≤6000。推荐默认清理候选（floor2更省但不够k4）。见`stage_i_member_floor.md`。
- 存储量化：**mu/scale用fp32，成员存相对mu的offset fp16**（不要绝对fp16！live绝对值可达52k，绝对fp16会毁掉门控）；k4多线索下top1 99.59%、T1.5/T2门控100%精确不降；491条k4记录payload约0.754MB。见`stage_i_compact_quantization.md`。
- 真实快照组合影子：B6000 **floor4清理+tiered25折**：高10%218/218在身体、带成员34、高25%546/546在身体、普通区有成员249。见`stage_i_shadow_combined.md`。
- 推荐组合：`protected_floor4 + tiered25 + 补peak记录器(mu fp32+成员offset fp16) + 同驻居多线索k4（先只读影子）`；仍需妈妈确认后按B1→影子→B2→B3→B4顺序小步实施。

## 长期churn与配额（2026-12-20晚后段）

- 5轮“加50新区→折回150区”合成（20seeds）：最初50个高惊讶老区在身体里的保留率：recency0%、curve0%（首轮50→42→第3轮0）、tiered10 15.8%、**tiered25 44.1%**；tiered25是延缓不是终身——旧高惊讶会掉出当前peak前25%保护层，被curve折走。
- 换成累积重要度保护（score=peak×assigned）：老高保留90.9%，但新高peaks区仅4.55个（当前peak为27.95）——越粘老，新难忘越进不来；
- 混合配额（历史/当前 50/50）：老59.8%、新高20.1，介于两者之间；75/25→老77.7%/新高11.15；25/75→老47.6%/新高26.2。**保护层座位零和，没有同时最大化老与新**；需要妈妈/设计定比例或做时间衰减/自适应配额。
- 真实监控19:31：总成员12000（从12004被清理回来）、有成员区524（-1），高惊讶前10%仍34/218；P2健康；记录器缺口未变。
- 推荐组合中的折叠策略也可选“50/50混合配额”而非纯tiered25（更照顾老难忘但普通/新难忘让位）；仍只是研究函数，未接活体。

## B1记录器补丁状态（未应用，已验证）

- 候选补丁 `docs/2026-12-20_stage_i_b1_candidate.patch`：`ExternalMemory.append`加`schema_version=2`、`_peak_surprise`、deque/ndarray→list；并加**diverse代表成员cap4**、`member_count`/`member_samples`/`member_sampling`。
- 临时副本Dummy验证通过（8成员→4、peak保存、旧记录可读）；临时真实live验证：524个有成员区→临时JSONL **6.58MB**（均13.2KB/条），读回524条全部peak/成员正确、max4；若全量members会30.7MB。仓库`external_memory.py`未改、P2未因此重启。
- 等妈妈同意后按：apply补丁→加入正式测试→相关/全量回归→影子验证→备份重启P2。
- 护栏后P2持续稳定：19:36 sample dialogue_memory 276.6KB（没有再次膨胀），health ok；总成员12006（新成员增长中，清理会压回12000）；笔记本缺口未变。见`stage_i_memory_monitor.md`。
