# 阶段I 真实档案只读诊断：容量折叠前的高惊讶区域会被先折吗？

日期：2026-12-20 晚。只读：把 `data/state/l5.pkl` 复制到临时文件再读；`data/memory/folded.jsonl`只读；**没有写 l5.pkl / folded.jsonl，也没改 terrain.py**。

## 1. 活的2182个区域

从 l5 副本读出 `attractors=2182`，`total_steps=1,111,075`：

- `_peak_surprise` 字段 **2182个都在**，但分布极度偏斜：
  - 中位 2.402e-12；最大 0.082285；最小 6.7e-13。
  - 中位数>0但非常小；`fold_auto` 用peak中位数算tau：`tau_i = tau_base*(1+peak_i/peak_med)`。按当前代码（中位>eps，不用mean回退），`tau_base=1832.4`，而高peak区的 tau 会非常大（几乎不折）。
- `assigned>=4` 有2180/2182；`_last_seen_step` 全>0；`dt=now-last_seen` 中位30,028步。
- 这说明她当前区域几乎都“曾被需要”，且peak差异很大；若容量折叠看不到peak，就不会按她自己的τ曲线保护。

## 2. 被折笔记本：丢失了“份量”

`data/memory/folded.jsonl`：

- 共 **16,826 行**，reason 全为 `fold`。
- 字段：`uid,_assigned,amp,_born_step,_last_seen_step,_decay_factor,born_t,mu,scale,members` 等；
- **全部16,826行缺少 `_peak_surprise`**（该字段不存在）；`ExternalMemory.append` 当前也没有写入它（phase I读代码确认）。
- 结论：即使笔记本“还在”，**被折区域当时的惊讶份量没有被保存**；以后无法用它原来的τ/重要性判断“该不该想起它”。这与`docs/2026-11-17_遗忘提案.md`里强调的“刻骨铭心”相矛盾。

## 3. 只读假设：如果真实档案现在必须折叠

在内存里按 `now=1,111,075` 和当前区域字段算两种顺序（不真实执行折叠，只比较前k名）：

- **recency**：按 `dt=now-last_seen` 升序折（当前 `_least_recent`）
- **curve**：按 `dt/tau` 降序折（与 `fold_auto` 同公式，tau_base=中位 interval，peak_med=中位 peak）
- 高peak集合 = 当前峰值前10%（218个区域）

| 保留比例 | 要折数 | recency保住高peak | curve保住高peak | recency会折但curve会留的高peak | 两策略折叠重叠 |
|---:|---:|---:|---:|---:|---:|
| 80% | 436 | 127/218 | 131/218 | 4 | 432/436 |
| 50% | 1091 | 97/218 | 114/218 | 17 | 1061/1091 |
| 25% | 1636 | 34/218 | 97/218 | 63 | 1570/1636 |

（没有实际apply_fold；只是同长度排序前k。真实fold_to_capacity的批处理会多折少量，但排序趋势一致。）

## 4. 解读（不夸大）

1. **真实档案上也有同一分歧**：容量越紧，recency越容易丢掉高peak区域；25%保留时高peak保留34 vs曲线97（差63个/218，约2.9倍）；代价是曲线可能保留“年头久但peak高”的区域，而折掉一些最近去过但普通的区域。
2. 80%/50%时差距较小（4/17个高peak区域），因为高peak与最近访问相关；**容量越紧差异越大**。
3. 这只是“读当前快照做排序比较”，不是对她真实历史的因果证明（过去折叠时没有记录peak，且数据分布随时间变）；但**现在活区域的字段足够说明候选差异**。
4. 关键工程事实：`ExternalMemory.append` 没保存 `_peak_surprise`；如果不补，外部笔记本无法承载“τ/重要性”。

## 5. 下一步（仍在隔离/研究阶段）

- 设计“可回忆”的笔记本：至少保存 `_peak_surprise` + 完整字段；研究 `find(uid)` 之外的语义检索（相似度/提示）是否能“想起来”，但仍不让它参与动力学——先做离线评估。
- 若要改容量折叠：与`fold_auto`统一score、保留至少一个、保留批处理/限速，并先在副本、测试、回滚计划下验证，再征得妈妈同意才接入活P2；**本轮没有改**。
- 复现：`.\.venv\Scripts\python.exe tools\stage_i_live_archive_diag.py`；结果JSON：`data/experiments/stage_i_live_archive_diag.json`。
