# 项目系统验收

## 当前验收

```text
build = r301
P2 = healthy
project = {}
gate = no_allowed_source
```

项目历史：

```text
总数 16
完成 9
放弃 7
完成率 56.2%
主题 10
阶段 49
阶段成功率 10.2%
来源 unknown 4 / input 3 / self 9
```

## 已实现

- 目标来源：input / concern / self / memory / recall；
- 只有 input / concern / self 可建项目；
- 项目创建：3 次允许来源尝试、主题清洗、预设拦截、上项目规避；
- 阶段：最近 12 条；
- 完成：3 次成功或 2 目标且净进度 ≥ 0.002；
- 放弃：3 次失败；
- 自传：started / completed / abandoned；
- 输入桥：`tools/feed_input.py`；
- 统计与审计工具。

## 真实 input 样本

```text
text = 好好睡觉
source = input
stages = 3
status = abandoned
```

`好好睡觉` 未完成；`向目标前进` 完成。

## 边界

- 非预设项目完成样本为 1；
- 当前项目空是因为来源窗口全是 memory；
- 历史 15 条项目 source=unknown。
