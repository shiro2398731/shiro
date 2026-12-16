# 当前验收证据

## 全量测试

```text
python tools/run_suite.py
结果：通过（exit 0）
```

覆盖：来源门禁、项目、阶段、预设、持久化、事件、审计、健康、soak、报告。

## Live

```text
build = r301
P2 = healthy
active = 早点记住 (memory)
project = {}
gate = no_allowed_source
goal_total = 2715
errors = 0
```

## 项目统计

```text
总数 16
完成 9
放弃 7
完成率 56.2%
主题 10
旧自述污染 0
阶段 49
阶段成功率 10.2%
来源 unknown 4 / input 3 / self 9
```

## 真实 input 证据

```text
tools/feed_input.py "好好睡觉"
→ source=input
→ 3 次允许来源尝试
→ 项目创建
→ 3 阶段
→ abandoned
→ 自传 started + abandoned
```

## 审计

- 项目 source 合法；
- 项目主题不在预设表；
- gate 与项目状态一致；
- active 与 blocked 不矛盾；
- 状态年龄在阈值内。

## 边界

- 非预设项目完成样本 0；
- 当前项目空，来源窗口 memory 32；
- 历史项目 15 条 source=unknown；
- 主观体验/意识未证明。
