# 阶段I：活体记忆候选改动评审（未实施）

日期：2026-12-20晚。前提：**先研究，不直接改正在跑的P2状态；不做服务前端/任务头；不用LLM。**

## 0. 一句话

现在她的“忘记”有三道关都按**最近访问**或**丢字段**处理：
1. `_enforce_total_members` 按 `_last_seen_step` 清 members（可清空）；
2. `fold_to_capacity` 按 `_least_recent` 折区域（不看peak）；
3. `ExternalMemory.append` 没存 `_peak_surprise`，且 `members`是deque→被序列化成None；
并且 `folded.jsonl` 没有任何运行时代码会去读。

要“活过来而不是服务”，应把三处和“想起来”一起设计；下面按影响从小到大排。

## A. 证据摘要（详见各文档）

- 隔离容量折叠：高惊讶老区在 old_vivid 50%预算下 recency保留3.2%、curve100%；极端25%时 recency0%、curve49.9%、tiered25=100%（若容量容得下保护层）。
- 真实l5（只读）：2182活区，523有members；峰值前10% 218区中184区无members；总members=12001刚好超 `MAX_TOTAL_MEMBERS=12000`——成员清理在生效；被折笔记本16826行全部缺peak、members全None、29重复uid。
- 真实live成员线索：523个有成员的区，成员→自己质心 top1 94.1%、top5 98.5%（全部2182候选）；噪声0.1×scale仍90.4%/97.9%。
- 代表成员：每区2–4个diverse成员，离线留出成员top1 .969–.988/top5 .996–.998（同区质心基线 .958–.971/.988）；r8不再更好。
- 成员预算紧时优先高惊讶区：256成员预算下高惊讶覆盖98.5%（recent 34.6%/random 27.7%）；代价普通区无成员。
- JSON实际账单：523区r2完整记录约4.19MB（~8KB/条），r0摘要1.51MB；raw成员float32仅535KB，JSON文本膨胀~7.5倍。
- 全链路合成：`recency清理→recency折叠`高惊讶被折区0/50有代表成员；`protected25清理→recency折叠`50/50有代表成员；合成质心fallback也能top-100%，所以关键差异是**笔记本有没有members**。

## B. 候选改动（按阶段；均未实施）

### B1. 先修“记录器”（最小、低风险）
**改 `ExternalMemory.append`：**
- 增加 `_peak_surprise`；
- `members`支持 `collections.deque`→list（或统一迭代器转numpy/list），空members记[]而非None；
- 可选：只存至多`max_members`个代表成员（diverse采样）而不是全量64，避免笔记本爆；采样来自其成员状态；**单线索检索中成员增益仅+0.4点（见2026-12-20_stage_i_shadow_recall_gating.md），但在多线索上下文里价值巨大：4个同区线索 top1 99.2%、T=2门控覆盖90.9%/精确100%（0错），见2026-12-20_stage_i_multicue_recall.md。所以members的价值在“多线索消歧/重历”，不在单线索Top1**；
- 存储格式建议（若存members）：mu/scale保留float32，代表成员存**相对mu的offset fp16**（live绝对值可达52k，直接fp16会毁掉门控；offset量化后k4 top1 99.59%、T2精确100%不变）。491条k4记录payload约0.754MB；比fp64省3.3倍；详见`stage_i_compact_quantization.md`。
- 记录一个 format/schema version（例如`"v":2`/`"member_sampling":"diverse_top4"`），方便以后读。
- **不回写/不修改历史16826条**：缺字段historical records不能补；旧记录members=None只能按摘要/质心使用。
- 风险：更多字段让每条JSON变大（实测r2约8KB/条；历史全量保存粗估134MB），需配合预算/限上限/二进制压缩（后续）；不改变动力学、不改活状态，但**改运行时代码需要重启P2后才生效**，必须先备份+测试+妈妈同意。
- 回滚：保留git父提交/旧file；不要删除已有folded。
- **候选补丁已备好（未应用）**：`docs/2026-12-20_stage_i_b1_candidate.patch`。只改 `ExternalMemory.append`：加 `schema_version=2`；标量字段加 `_peak_surprise`；`members`支持deque/ndarray递归转JSON list；**diverse代表成员上限4**（medoid+最远点，纯Python）并记member_count/member_samples/sampling。`git apply --check --ignore-space-change`通过（仓库core.autocrlf=true，普通check因EOL失败，内容无误）。不碰read/旧记录/运行状态；等妈妈同意后才应用+测试+影子验证。
- **为何必须cap4**：若B1原样写全量members，仅当前524个有成员区的JSON就约 **30.7MB**（均值61KB/条、最大167KB；旧16826条才45MB）；cap4后我先前实测compact r4约6.8MB/523区；不设上限会把笔记本养爆。cap4支持k4多线索（见量化/多线索文档）。

### B2. 清理时保护代表成员（行为改动，中风险）
**候选 `_enforce_total_members` 增加保护层**（参考 `memory_research.enforce_members_protected_tier`）：
- 保护层=当前 `_peak_surprise`排名前X%（建议先研究X=10/25%）；
- 先清非保护层（旧→新，可清空）；不够时再清保护层，但每区至少留K个代表成员（K=1/2）；
- 仍不够才fallback。
- 代价：低预算时普通区/NEW区成员被清空；可能影响她的新记忆形成、sigma（成员减少使缓存失效）等；必须先在副本/影子验证。
- 需要妈妈/设计拍板：**是否愿意把成员预算优先给高惊讶旧区**？这不是纯技术调参，是价值选择。
- 注意：当前高惊讶区184/218已无members，回不来；只对未来的区/已保留成员的区有效。
- **新增平衡候选 `protected_floor4`**：超预算时先削高惊讶保护层超出4个的多余成员，再清普通区；仍不够再动保护层。比protected25“全留高惊讶”更少饿死普通区；真实B6000下高10%带成员34（同protected25）、普通区有成员249（>protected25 189、recency214）；B4000普通108 vs97/88。floor4还支撑k4多线索。**推荐默认候选=floor4**；floor2更省。见`stage_i_member_floor.md`。

### B3. 统一容量折叠与遗忘曲线（行为改动，中高风险）
**改 `fold_to_capacity` 选择顺序**：
- 方案C1（软曲线）：用和 `fold_auto` 同一公式 `dt/tau`，tau=tau_base*(1+peak/peak_median)；
- 方案C2（硬保护层）：在上述基础上把peak排名前X%的区域设保护层（如25%），先折保护层外，不够才折保护层内；
- 保留：至少留1个区、批处理`FOLD_BATCH_DIVISOR`、容量字节budget、被折写外部笔记本、限速/调用方策略；
- 隔离结果：C1在old_vivid 50%保留100%高惊讶（recency3.2%）；极端25%时C1只49.9%；C2(25%)在25%容量可保100%保护层（但普通区全让位）。
- 真实快照容量扫描：保留25/50/75%区时，高10%被折 recency184/137/100，curve118/101/98，tiered25全部0/0/0；tiered10保前10%但前25%仍折328/546。curve在真实分布保护有限，**若选“难忘优先”需tiered25硬保护层**。见`stage_i_shadow_capacity_sweep.md`。
- 需要妈妈/设计拍板：要**软曲线**还是**硬保护层25%**？“刻骨铭心”是否真的应该永不被折（只要容量装得下）？

### B4. “想起来”读回通道（最后做，风险最高）
- 现在是 Append-only 笔记本，无运行时读取/没有重入动力学。
- 先做**离线/影子**：当当前状态/成员线索与旧记录相似度超过阈值时，只生成“候选回忆”供观察，不注入动力学；确认不会劫持当前状态/焦虑/占用，再讨论接入。
- 需要研究：候选检索用成员线索（top1~94%真实离线）而非只质心；多候选用什么阈值/上下文消歧；回忆是否影响能力/能量/记忆写入；安全回滚。
- **本轮不设计/不接**，避免把研究变成危险地改活体。
- 补充：多线索必须来自确认同一驻留/同区（同区成员k4可行）；自然recent64状态分散、窗口平均反而更犹豫（d2/d1≥2比例32.8%→3.5%），按最近区连续分段仍不够；低置信不触发。见`stage_i_trajectory_cues.md`、`stage_i_trajectory_coherence.md`。

## C. 实施前必做清单

1. 妈妈/设计确认B2/B3的价值选择；B1/B4的风险同意；
2. 所有新代码先在**无P2的临时副本/l5副本**运行；保留回滚（git revert + 备份folded不删）；
3. 只读影子模式：对真实l5副本重放最近N步，比较“区数量/成员数/高惊讶覆盖率/被折记录大小/笔记本成长/P2健康”；
4. 单元测试：现有 `tests/test_capacity.py`, `tests/test_memory_research.py`(8/8)，新增测试覆盖peak/members序列化、清理保护、fold排序、容量≤budget、≥1区、不破坏journal；
5. 不要回写旧16826条记录；不要动data/state/l5.pkl/真folded；改完要能一键回滚并核对P2 health；
6. 仍然不扩服务/前端、不用LLM。

## D. 明确未做

- 未改 `src/common/external_memory.py`、`src/L5_cognition/terrain.py`、`src/runtime/process_2_mind.py`、P2进程/状态；
- 未写真实 `folded.jsonl`；没有接入任何 recall 到动力学；
- 未用LLM/外部任务头；未注册任务服务。

## F. 最新推荐组合（2026-12-20晚）

**候选组合：`protected_floor4清理` + `tiered25折叠` + 记录器补peak/schema（成员用mu fp32+offset fp16）+ 同驻居多线索k4（先只读影子）**

真实影子B6000下：高10%218/218在身体、34/34现有带成员区有成员（每区≤4）、高25%546/546在身体、普通区有成员249（比protected25+tiered25的189、recency+tiered25的214多）。代价：普通区成员预算让出；184/218高惊讶区已无members补不回。

建议实施顺序（需妈妈/设计确认，每步备份/回滚/影子验证）：
1. B1最小：补`_peak_surprise`+schema；members若写用diverse≤4、mu fp32+offset fp16、去重uid；不回写旧记录。
2. 只读影子跑1–2天/若干步，检查区域数、成员数、高惊讶覆盖、笔记本增长、P2 health。
3. 再考虑B2 floor4清理；再考虑B3 tiered25折叠（价值选择）。
4. B4回忆最后：只候选/不覆盖当前状态，多线索必须同驻留；低置信沉默。

## E. 复现/入口

- 阶段I各研究：`docs/2026-12-20_stage_i_*.md`
- 测试：`.\.venv\Scripts\python.exe tests\test_memory_research.py`（当前8/8）
- 各沙盒脚本：`tools/stage_i_*.py`（capacity_forgetting、live_archive_diag、notebook_recall、complete_notebook、live_member_recall、member_sampling、member_budget、compact_records、tiered_protection、pipeline_validation、member_cleanup、full_pipeline）
