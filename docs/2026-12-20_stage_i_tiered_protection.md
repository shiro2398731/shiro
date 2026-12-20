# 阶段I：分层保护 vs 纯曲线 vs 最近访问（容量折叠）

## 方案

在隔离临时StateSpace（200区域、20seeds×3分布×3预算）比较：

1. **recency**：现行 `fold_to_capacity`，按dt最近访问；
2. **curve**：`fold_to_capacity_curve`，按 `dt/tau`，τ由peak_surprise决定（同`fold_auto`）；
3. **tiered10/25**：先按 `_peak_surprise` 排名取前10%/25%作为**硬保护层**；容量折叠优先折保护层外（按dt/tau），保护层外折完/仍超预算才折保护层（保护层内按dt/tau）；
   - 始终≥1区域，容量≤预算，批处理与外部笔记本规则同前；
   - 候选代码 `memory_research.fold_to_capacity_tiered()`，**未接运行terrain**。

数据分布同前：orthogonal / old_vivid（高惊讶+老）/ recent_vivid（高惊讶+近）。

## 高惊讶区保留率（20seeds mean±std）

| 场景 | 容量保留 | recency | curve | tiered10 | tiered25 |
|---|---:|---:|---:|---:|---:|
| orthogonal | 80% | .776±.039 | 1.000 | 1.000 | 1.000 |
| orthogonal | 50% | .497±.040 | 1.000 | 1.000 | 1.000 |
| orthogonal | 25% | .256±.036 | .512±.031 | .602±.042 | **1.000** |
| old_vivid | 80% | .565±.059 | 1.000 | 1.000 | 1.000 |
| old_vivid | 50% | .032±.035 | 1.000 | 1.000 | 1.000 |
| old_vivid | 25% | .000±.000 | .499±.004 | .499±.004 | **1.000** |
| recent_vivid | 80% | 1.000 | 1.000 | 1.000 | 1.000 |
| recent_vivid | 50% | 1.000 | 1.000 | 1.000 | 1.000 |
| recent_vivid | 25% | .698±.056 | .869±.045 | .878±.040 | **1.000** |

（各配置 keep_fraction：80%≈0.78、50%≈0.485、25%≈0.245–0.250；tiered25在25%预算时保留50个区，能装下全部top25%高惊讶区。）

## 观察

1. **保护层25%在极端容量压力下有明确价值**：容量只能留25%时，纯curve在old_vivid只保住49.9%高惊讶区（因为部分普通区也有大dt/tau）；tiered25保住 **100%** 高惊讶区（正好25%容量），代价是普通区几乎全折。
2. **保护层10%不够**：极端25%容量时tiered10与curve几乎相同（old_vivid .499；orthogonal .602 vs .512略好，recent .878略好）；因为10%保护层装得下，但剩下15%容量仍会被高dt/tau普通区/高惊讶区竞争。
3. 容量80%/50%时保护层无额外坏处：curve已能保住top25%；
4. **不是免费**：保护层在严重容量压力下会让普通区域全让位；真实系统是否要硬保top25%、“刻骨铭心”是否真的等于终身不忘，需要妈妈/设计拍板；该候选还基于合成峰值分布。
5. 这是“分层保护”目标的一个明确取舍：硬保护保证重要区在可容纳范围内不被普通高dt区挤掉；若容量连保护层都装不下，fallback会动保护层，不是绝对不忘。
6. 测试 `tests/test_memory_research.py` 7/7（含 tiered25在25%预算保全部5个高惊讶区）；未改terrain/活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_i_tiered_protection.py
.\.venv\Scripts\python.exe tests\test_memory_research.py
```
结果JSON：`data/experiments/stage_i_tiered_protection_results.json`（不入git）。
