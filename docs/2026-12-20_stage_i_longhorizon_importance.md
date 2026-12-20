# 阶段I：长期churn下“累积重要度保护”——老难忘会挤掉新难忘

## 问题

上一轮发现当前峰值前25%硬保护（tiered25）在5轮“加50新区→折回150区”后只保住原高惊讶区44.1%：旧高惊讶被后来高峰值挤出保护层。若改用**历史/累积重要度**选保护层，能否让老难忘更久？代价是什么？

## 方法

同上一轮合成churn（20seeds，初始200区含50高惊讶老区；每轮加50新区含25%高惊讶、折回150区，5轮；临时StateSpace）。`memory_research.fold_to_capacity_tiered_score(score_fn=...)`按任意重要度选前25%保护层，比较：

- `peak`：当前 `_peak_surprise`（=上一轮tiered25基线）；
- `peak × log1p(assigned)`：按访问次数对数加权；
- `peak × assigned`：按访问次数线性加权；
- `peak × log1p(assigned) × age`：再加年龄（更老权重更大）。

指标：最初50个原高惊讶区5轮后仍在身体的比例；身体中高peaks区总数；其中**新出现的高峰区**数量（衡量新记忆有没有被挤掉）。

## 结果（20seeds mean）

| 保护层评分 | 原高惊讶区保留率 | 当前高peaks区数 | 其中新高peaks区 | trace(seed0) |
|---|---:|---:|---:|---|
| peak（当前峰值） | 44.1% ±8.0 | 50 | **27.95** | [50,42,29,27,26] |
| peak × log1p(assigned) | **83.2%** ±3.0 | 50 | **8.40** | [50,44,44,43,43] |
| peak × assigned | **90.9%** ±2.5 | 50 | **4.55** | [50,47,46,46,46] |
| peak × log1p(assigned) × age | **98.0%** ±0.0 | 50 | **1.00** | [50,49,49,49,49] |

（高peaks区数固定50因为保留区=150的top25%保护层全部是高peaks；区别在于保护层里有多少新经历。）

## 观察——没有免费的午餐

1. **粘性历史权重确实保住老难忘**：老高保留从44%提高到83%/91%/98%；最极端年龄权重几乎“只认旧高区”。
2. **但新高几乎进不来**：新出现的高peaks区从27.95个（当前peak排名）跌到8.4/4.55/1.0——如果按历史/年龄保护，“新的难忘经历”几乎没有机会进入保护层，旧的永远占位。
3. 当前峰值排名（tiered25）不是“忘旧”，而是**让新旧难忘竞争保护层**：老的会被更高的新hot挤出（所以老保留44%）；历史保护反过来会饿死新。
4. 因此需要的是妈妈/设计的**价值平衡**，而不是单一“越保护老越好”：可考虑**配额分桶**（例如保护层一半给历史累计、一半给当前峰值）、时间衰减的累计重要度、或“新经历有最低保障座位”；这是下一步可选研究方向。
5. 全部是合成长期churn，不代表她的真实寿命分布；但提醒决策不能只看老区保留率。未接活P2/terrain；只读/临时沙盒。

## 测试

- `memory_research.fold_to_capacity_tiered_score`增加；`tests/test_memory_research.py` **10/10**（新增按 cumulative assigned 保护测试）。
- 工具：`tools/stage_i_longhorizon_importance.py`；结果JSON：`data/experiments/stage_i_longhorizon_importance_results.json`（不入git）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_i_longhorizon_importance.py
.\.venv\Scripts\python.exe tests\test_memory_research.py   # 10/10
```
