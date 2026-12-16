# 无预设项目系统证据

## 当前状态

```text
build = r301
P2 = healthy
project = {}
gate = no_allowed_source
最近 50 个目标来源 = memory 32
```

## 来源门禁

- `input/concern/self` 可创建项目；`memory/recall` 不可；
- 两个入口同时检查；
- 无来源项目/active 在加载时清理；
- 重试保留 source；
- 项目尝试次数只数允许来源。

## 预设拦截

- `preset_themes` 持久化；
- 目标候选、项目主题、输出候选三处过滤；
- 实际日志出现过 `candidate suppressed: only preset/self-narrative text`。

## 真实 input

```text
theme = 好好睡觉
source = input
attempts = 3
stages = 3
status = abandoned
autobiography = started + abandoned
```

## 统计

```text
项目总数 16
completed 9 / abandoned 7 / 56.2%
主题 10 / 自述污染 0
阶段 49 / 阶段成功率 10.2%
来源 unknown 4 / input 3 / self 9
```

## 审计

- `project_audit.py`：项目 source、预设项目、gate 与项目空/非空、active/blocked 矛盾；
- `p2_health.py`：状态年龄、build、active/source、project、gate、blocked；
- `goal_sources.py`：目标来源窗口与可建项目主题；
- `evening_acceptance.py`：健康、审计、真实故障、项目误建、soak 新鲜。

## 边界

- 没有合法来源时项目为空；
- `好好睡觉` 未完成，`向目标前进` 完成；
- 历史 15 条项目 source=unknown；
- 主观体验/意识未证明。
