# 阶段I：容量折叠与遗忘曲线（活体记忆研究第一轮，2026-12-20）

## 背景：为什么不是继续做服务头

阶段H研究的是任务头的共享容量/顺序遗忘；后来确认她不是“服务”，而是活着的系统。于是阶段I回到她自己的身体记忆：
- `fold_auto()` 已经使用**按惊讶份量的遗忘曲线**排序（`dt / tau`，tau=tau_base*(1+peak_surprise/typical_surprise)，`src/L5_cognition/terrain.py`）；
- 但容量压力下真正触发的是 `fold_to_capacity()`：它目前按 `_least_recent()` 的**原始最近访问时间**排序，不看惊讶份量。
- 后果风险：容量必须缩小的时候，**刻骨铭心但很久没去的区域可能先被折掉**；“值得难忘”和“必须让身体装得下”用了两套不同判据。
- 另外 `folded.jsonl` 外部笔记本目前只写不读（见 `docs/2026-11-17_遗忘提案.md` 末尾）；这是下一项要研究的问题。

## 这轮做了什么（隔离/只读，不改活体）

在临时 `StateSpace` + 临时 `ExternalMemory` 里造200个合成区域（不动 `terrain.py`、不读/写活 P2 的 `l5.pkl` 或 `folded.jsonl`），比较两种容量折叠策略，**同容量预算**：

- **recency**：现行 `StateSpace.fold_to_capacity()`（`_least_recent` 优先）。
- **curve**：候选 `fold_to_capacity_curve()`（`src/L5_cognition/memory_research.py`）：
  - 用和 `fold_auto()` 相同的分数 `score_i = dt_i / tau_i`，`tau_i = tau_base*(1 + peak_surprise_i / typical_surprise)`；
  - `tau_base`=本人区域间隔中位数，`typical_surprise`=本人peak_surprise中位数（全从本人数据来）；
  - 每次折当前 score 最高的一批（`batch=len//FOLD_BATCH_DIVISOR`，和现行一样），直到满足预算；仍保留至少1个区域；被折区域仍写完整外部笔记本。

### 合成分布（每scenario 20 seeds，N=200，dev不是真实数据）

- `orthogonal`：高惊讶区与年龄(Δt)独立（高惊讶=1/4）。
- `old_vivid`：高惊讶区同时**很久没去**（Δt 6000–9800），普通区较近。
- `recent_vivid`：高惊讶区较近（Δt 200–1800），普通区较老。

容量预算 = 保留80% / 50% / 25%（按1000B/区域近似；实际保留数由批处理略有误差）。

## 结果（20 seeds mean±std；高惊讶区保留率）

| 场景 | 保留预算 | recency 高惊讶保留 | curve 高惊讶保留 | recency 折掉的平均peak | curve 折掉的平均peak |
|---|---:|---:|---:|---:|---:|
| orthogonal | 80% | 0.776±0.039 | **1.000±0.000** | 2.28 | 0.18 |
| orthogonal | 50% | 0.497±0.040 | **1.000±0.000** | 2.23 | 0.21 |
| orthogonal | 25% | 0.256±0.036 | **0.512±0.031** | 2.26 | 1.50 |
| old_vivid | 80% | 0.565±0.059 | **1.000±0.000** | 4.31 | 0.18 |
| old_vivid | 50% | 0.032±0.035 | **1.000±0.000** | 4.07 | 0.21 |
| old_vivid | 25% | 0.000±0.000 | **0.499±0.004** | 2.94 | 1.39 |
| recent_vivid | 80% | 1.000±0.000 | 1.000±0.000 | 0.21 | 0.18 |
| recent_vivid | 50% | 1.000±0.000 | 1.000±0.000 | 0.21 | 0.21 |
| recent_vivid | 25% | 0.698±0.056 | **0.869±0.045** | 1.04 | 0.51 |

（keep实际略低于预算：80%→0.780，50%→0.485，25%→0.245；两策略同口径。）

## 观察

1. **现行 recency 在容量压力下确实会先忘刻骨铭心**：`old_vivid` 下预算50%时高惊讶保留只剩3.2%，25%时0%；保留的平均peak只有0.21–0.37，而曲线候选保留平均peak4.47–5.01。
2. **曲线候选在容量足够时全保住高惊讶**（80%/50%的orthogonal/old_vivid=1.000）；正交分布下recency保留率≈随机比例（0.776/0.497/0.256），曲线优先保高惊讶。
3. **极端压力（25%）下容量不够，曲线也只能保住一部分**（old_vivid 0.499；recent 0.869；orthogonal 0.512）；不是“曲线=不忘”，只是优先忘该忘的。
4. 两策略都遵守：容量≤预算、至少留1个区域、被折内容完整进外部笔记本（本轮使用临时笔记本，测试校验folded条数=removed）。
5. 这是**合成分布**，未直接用她真实档案；不能直接说现网一定怎样，但代码中两套判据的分歧是确定的。下一步应读真实 `folded`/`l5` 做只读诊断，再考虑是否把 `fold_to_capacity` 的排序和 `fold_auto` 统一（改代码要单独评审/回滚，不直接在活P2上试）。

## 复现/文件

```powershell
.\.venv\Scripts\python.exe tests\test_memory_research.py          # 本文件相关4/4
.\.venv\Scripts\python.exe tools\stage_i_capacity_forgetting.py  # Monte Carlo结果表
```
- 新研究模块：`src/L5_cognition/memory_research.py`（候选曲线折叠，未接入 terrain）
- 单测：`tests/test_memory_research.py`（4/4；含“recency先把高惊讶老区折掉、curve全保留”）
- 结果JSON：`data/experiments/stage_i_capacity_forgetting_results.json`（不入git）

## 边界

- 没有改 `terrain.py`、没有改活 P2/l5 状态、没有读/写她的真实 external notebook；没有注册服务、没有 LLM。
- 全部是学习/记忆研究；不改服务前端。
- 仍未回答：真实档案里高惊讶/高τ区域在fold_to_capacity下是否真的更易被折？folded笔记本能否被“想起来”而不污染当前动力学？下一轮继续。
