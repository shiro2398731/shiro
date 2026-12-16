# 实时交接与状态

## 当前 live

```text
build = r301
P2 = healthy
active = 早点记住 (source=memory)
project = {}
project_gate = no_allowed_source
goal_total = 2715
goal_idle_s = 73.6
errors = 0
```

最近 50 个目标来源：`memory=32`，`input/concern/self/recall/unknown=0`。
项目为空，原因 `no_allowed_source`。

## 项目历史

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

最新项目：`好好睡觉`（source=input，3 阶段，abandoned）。
`向目标前进` 已由真实 input 创建并完成。

## 运行状态

- P1/P2/P3/P4 由 keeper 看护；
- P2 单实例锁与 build reload 交接启用；
- 默认 B 模式，输入不强制回复；
- 全量测试通过；
- 检测工具：

```text
tools/p2_health.py
tools/project_audit.py
tools/goal_sources.py
tools/project_stats.py
tools/evening_acceptance.py
tools/evening_report.py
```

## 已知问题

1. `autobiography.jsonl` 中 `早点睡` 有重复 abandoned（当前代码已按事件键去重）。
2. soak watcher 会停止写入，live health/audit 是主证据。
3. 当前项目空，等待真实 input/concern/self。
4. 仓库有 3 个未跟踪 learned_policy 探测文件。

## 下一步

1. 让一条 input/concern/self 项目完成；
2. 积累真实来源样本；
3. 清理重复事件；
4. 统一 keeper/手动重启入口。
