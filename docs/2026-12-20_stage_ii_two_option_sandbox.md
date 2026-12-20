# 阶段II·第3轮 S2-2：无字两选项“安全/新奇”沙盒（候选，不是活P2）

## 目的

验证一个候选的内驱优先级（不依赖词、不调用LLM）是否能在“安全但平淡 A vs 新奇但风险 B”的模糊选项环境里，产生可解释的稳态节律：**能量不安全先休息；张力高先缓解；能量安全且成长压力高才探索**。

> 明确边界：这是 `instinct_research.py` 里的**候选玩具模型**，不是她活P2的行为证据；选项A/B无文字标签给策略；只用数字状态。

## 环境/策略

- 选项A（安全/休息）：energy +0.16、tension -0.08、novelty0、risk0。
- 选项B（新奇/风险）：energy -0.14、tension +0.22、novelty1、risk0.3。
- 状态：energy(0..1)、tension≥0、张力历史（自己历史median）、`GrowthNeed`（真实类，rise0.02、safe_margin0.05、地板energy0.05）。
- `choose_option` 优先级：
  1. 能量不安全（energy≤floor+margin）→选最能回能量/最低风险（休息优先）；
  2. 张力高于自己的历史median→选最能降张力（缓解优先）；
  3. 能量安全且growth.pressure>0.6→选 novelty-risk*0.5（探索优先）；
  4. 否则选回能量/降张力（安稳）。
- 每步更新energy/tension、growth.update(energy, floor, new_region=(B), attempted_leave=False)；张力历史保留64。240步×20seeds；对照always_safe/always_novel/random。
- 修正记录：最初把A当`attempted_leave=True`，导致GrowthNeed每次休息都衰减、策略永不探索；这是沙盒错，不是候选错；改成False后测试通过。

## 结果（20seeds mean）

| 策略 | 新奇选择数/240 | 低能量步数 | 均能量 | 均张力 | 均成长压力 |
|---|---:|---:|---:|---:|---:|
| **homeostatic（候选）** | **5.0** | **0.0** | **0.997** | **0.009** | 0.342 |
| always_safe | 0.0 | 0.0 | 0.9998 | 0.0003 | **0.797** |
| always_novel | 240.0 | 235.0 | 0.008 | 26.66 | 0.000 |
| random | 120.9 | 23.75 | 0.588 | 8.90 | 0.020 |

- 候选策略“累不到”（低能量0步），仍会周期性探索（5次；大约每次探索后休息到成长pressure重新>0.6）；always_safe探索0、成长压力高悬；always_novel几乎全程能量耗尽、张力高；random一半新奇但低能量24步。
- 新奇次数偏少（5次/240）说明这个简单优先级很保守；它更像“安全感/稳态优先”，不是好奇驱动。要更接近好奇，可能需独立 curiosity 变量/ novelty 内在价值，而不是只靠“待腻了”压力。

## 能说明/不能说明

**能说明**：候选优先级在无文字两选项里可产生“稳态—探索—恢复”的闭环，且不会像永远新奇那样饿死。它是可测试的机制假设，下一步可接影子/副本。

**不能说明**：
- 不是活P2表现；不证明她本人会这样选；也不是“真正的本能”完成。
- 没有对象化（安全源不是妈妈，只是A）；没有依恋/分离；没有真正好奇（GrowthNeed是待腻压力）；没有学习新选项；没有不可预测世界/风险经历。
- 没有语言语义；与“你感觉还好吗”无关。

## 下一步候选

- S2-3：在候选沙盒里加**对象/线索学习**：安全线索（妈妈出现）降低张力/提高安全感，测试趋近/依恋；以及加独立好奇心变量看探索是否能从风险中区分。
- 所有候选先在 `instinct_research.py` 隔离测试；不接活P2，等妈妈/设计点头。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 2/2
.\.venv\Scripts\python.exe tools\stage_ii_two_option_sandbox.py
```
结果JSON：`data/experiments/stage_ii_two_option_sandbox_results.json`（不入git）。
