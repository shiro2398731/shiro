# 阶段I：影子compact笔记本在真实快照上的端到端验证

## 目的

验证候选B1记录器在**真实l5快照**的形状/字段上能跑通：只读临时l5→为522个有≥2成员的区留出1个成员→用其余成员选2个diverse代表→生成完整记录（含peak）→写沙盒JSONL→从磁盘读回→用留出成员检索自己。**不是活笔记本**。

- 输入：`data/state/l5.pkl` 临时副本（只读）。
- 影子输出：`data/experiments/stage_i_shadow_notebook.jsonl`（只有测试/实验目录，**不写data/memory/folded.jsonl，不改ExternalMemory/terrain/活P2**）。
- 脚本：`tools/stage_i_shadow_notebook.py`；结果JSON `data/experiments/stage_i_shadow_notebook_results.json`。

## 结果

- 行数522（有≥2成员的区）；影子JSONL **4,178,242 B（4.18MB）**，均 **8,004 B/条**。
- 读回字段：`_peak_surprise`存在522/522；代表成员非空522/522；平均成员1.998；唯一uid522。
- 留出成员检索（候选=522条记录，区域得分=到代表成员最小距离）：
  - 成员代表 Top1 **95.8%**、Top5 **99.0%**
  - 质心基线 Top1 95.4%、Top5 98.7%
  - （同一留出查询/同一候选集比较；只高0.4点，r2的真实增益小于上一轮seed42的抽样结果，符合“多seed/留出会影响幅度”的预期。）
- 没写活状态/真笔记本；live_folded_untouched真。

## 解读/限制

1. **B1记录器候选在真实字段/数据规模上可行**：写JSONL→读回往返正常；peak/代表成员不丢；4MB量级对523活跃区可承受，但约8KB/条的JSON文本成本使“全历史都存”不可行，仍需要上限/压缩/只存重要区。
2. **r2代表成员的回忆增益可能很小**（本轮+0.4点top1；上轮leave-out seed42曾+1.15点），不要把上轮当成保证；如果回忆准确率优先，可能需r3–4或更多/更强消歧；但存储随之增加。
3. 这仍是静态留出成员检索，不是活体“想起”；不证明接入动力学安全。
4. 仍需影子模式/回滚/妈妈评审才能改活体；本实验已经用临时l5和实验目录JSONL做了最小影子验证。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_i_shadow_notebook.py
```
