# 阶段I：完整笔记本记录与成员线索回忆（沙盒）

## 目的

现实笔记本缺 `_peak_surprise` 且 `members=None`（见上一份文档）；这里先做隔离候选：把区域完整记下来（含peak、deque成员转list），验证JSON往返，并用成员状态当线索做最近质心回忆，估算存储代价。

## 候选记录

`src/L5_cognition/memory_research.py::complete_region_record(attractor)`（研究用，未接入 ExternalMemory）：

保存：`uid,_assigned,amp,_born_step,_last_seen_step,_decay_factor,born_t,_peak_surprise,mu,scale,members,member_count`。

- `members`：deque/任何可迭代→list[list[float]]；空成员记[]（不是None）。
- 单测：`tests/test_memory_research.py` 5/5（含JSON往返保留peak和2个deque成员）。

## 沙盒检索实验

- 200个128维区域（`mu~N(0,20)`，scale=10），每区4个成员状态=μ+噪声(σ=0.05×scale)；peak 1/4高（5–12），其余0.05–0.3；assigned 4–40、年龄100–9000步。
- 用曲线候选 `fold_to_capacity_curve` 折到约一半：实际保留97、折掉103（批量成组折叠导致不是恰好100）。
- 对每个被折区域，取它的一个成员状态做线索，在**全部被折记录的质心**里检索：
  - 附加噪声 0/0.02/0.05/0.1/0.2×scale（额外加在线索上）
  - **5档都 top1=1.000、top5=1.000**（n=103）。
- 完整记录103条：**13,004 B/条**；摘要记录（members=None且去掉peak）**2,737 B/条**；完整是摘要的 **4.75倍**（128维、4成员/区）。

## 解读（不夸大）

1. **可以设计出不丢字段的记录**：peak和deque成员都能保存并通过JSON往返；成员线索在这个分离良好（μ~N(0,20)、scale10）的合成空间里足够找回自己的质心。
2. **但这次top1全1.0太容易**：合成簇分离大；真实档案质心/最近邻间距密集（前文：真实recent到被折质心d1≈scale，1.2×内有2–5个候选），不能拿合成100%当现实回忆率。下一步必须用**真实live区域成员**（只读：live 2182区中523个有成员、最多64个）做线索评估。
3. **存储代价明显**：本沙盒4成员/区完整记录是摘要4.75倍；真实记录若平均成员更多（live 523区有成员，最大64），体积更大；需要限制成员数/量化/压缩或只存“高惊讶+少量代表成员”，否则外部笔记本会长得很快。当前未改运行时代码。
4. 仍是隔离研究：没有写真实folded/ExternalMemory，没有接入动力学，也没有调用LLM。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_memory_research.py          # 5/5
.\.venv\Scripts\python.exe tools\stage_i_complete_notebook.py
```
结果JSON：`data/experiments/stage_i_complete_notebook_results.json`（不入git）。
