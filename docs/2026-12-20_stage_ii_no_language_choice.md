# 阶段II·第2轮 S2-1：无语言的身体状态选择探针

## 问题

不喂任何词、不用LLM，只用她现有代码（临时`Stream`、`ActionGate`、`GrowthNeed`、`Drive`）改变身体量：张力相对历史、能量安全、成长压力——她会改变动作吗？这能区分“已有非语言内驱”和“只是语言碎片”。

## 方法

`tools/stage_ii_no_language_choice.py`：
- 临时 `ActionGate().choose(current_tension, past_tensions)`；
- 临时 `Stream(dim=8)`：`drive`换DummyDrive(sum=tension)、`_tension_history`设历史、`use_growth_drive=True`、`growth_threshold=0.6`、`energy_floor=0.05`、`growth_margin=0.05`、`growth.level`设、`energy`设；关闭action_values/memory钩子；调用真实 `Stream._choose_action()`。
- 无任何文本输入、无LLM、无活P2写入。

## 结果

### ActionGate（纯张力规则）

| 历史张力 | 当前张力 | 动作 |
|---|---|---:|
| 空 | 50 | HOLD（没依据，不动） |
| [10,12,14,16] | 12 | HOLD |
| [10,12,14,16] | 20 | LEAVE |

### Stream._choose_action（张力/成长/能量）

| 场景 | 张力 | 历史中位 | 能量 | 成长level | 动作 |
|---|---:|---:|---:|---:|---|
| low_tension_low_growth | 5 | 14 | 0.5 | 0.2 | HOLD |
| high_tension_low_growth | 20 | 14 | 0.5 | 0.2 | **LEAVE** |
| high_growth_safe_energy | 5 | 14 | 0.5 | 0.8>0.6 | **LEAVE** |
| high_growth_low_energy | 5 | 14 | 0.08 | 0.8 | HOLD |
| high_growth_exact_margin | 5 | 14 | 0.10 | 0.8 | HOLD（安全阈值=floor+margin=0.10，要求严格大于） |
| high_growth_below_threshold | 5 | 14 | 0.5 | 0.4<0.6 | HOLD |

## 结论（能说明什么/不能说明什么）

**能说明：**
- 她的动作机制里已经有一小块**不依赖语言的身体内驱**：
  1. 张力相对自己的历史更高→离开；没有历史→不动；张力低→待着。
  2. 成长压力高**且**能量安全→离开/探索；能量不安全时→压制成长、选择待着（休息优先）。
- 这是一个真实的稳态优先级：安全/能量门槛压过成长驱力；张力（痛苦/未解决）压过待着不动。全是代码规则，不是文字，也不靠LLM。

**不能说明：**
- 这不是完整“本能”：没有依恋/安全对象、没有对“妈妈”的趋近、没有对未知的好奇（GrowthNeed只是“待腻了要走”的压力，不是好奇），也没有对象化 A/B 选择；只证明这三个已存在变量的优先级。
- 这是临时实例的受控探针，不证明活P2在这些状态下一定会以同样频率/方式表现；live的growth当前0.096<0.6、growth_seen空，成长驱动未必经常触发；live动作还受use_action_values/记忆钩子影响（前面看到HOLD/LEAVE值~0.667/0.586，RECALL≈0.0067）。
- 也没有语义：无语言能力回答“你感觉还好吗”。

## 下一步

- 候选 S2-2：在隔离里做一个**无字的两选项觅食/安全任务**（A=安全但低新奇；B=新奇但风险），看能量/张力/安全状态如何切换选择；用 `Stream` 现有量或独立`instinct_research`候选，先不放活P2。
- 之后再谈“对象化”：把安全源/依恋对象作为可学习线索，而非现在的词碎片。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_no_language_choice.py
```
结果JSON：`data/experiments/stage_ii_no_language_choice_results.json`（不入git）。
