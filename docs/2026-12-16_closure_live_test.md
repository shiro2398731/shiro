# r309 内驱闭合：第一条 live 验证（2026-12-16）

## 样本

```text
主题：看懂Docker
source：self（她的笔记）
结果：abandoned
goals：3
closures：0
unresolved：3
```

## 阶段

```text
before     after      delta     tolerance  resolved
34407.76   34450.79   -43.04    6.84       false
34450.79   34449.12    +1.67    6.84       false
34454.21   34481.28   -27.07    6.84       false
```

## 解释

`need_resolved = (before - after) > need_tolerance`；
`need_tolerance = 最近 20 个目标 |need_delta| 中位数的一半`。

第 2 阶段确实正向改善，但只有 1.67，低于当前噪声带 6.84，不能算需要解决。
其余阶段张力上升，直接不闭合。项目按 `unresolved >= 3` 放弃。

这次失败符合新规则，不是阈值误判；没有改完成线，没有假主题。

## 当前判断

- 内驱闭合路径在 live 上可运行；
- 当前问题是成功率，而不是判定；
- 下一步要查的是为什么最近张力变化多为正向上升、行动选不到缓解张力的动作。

## r312：median 尺度

- 需要值从张力总和改为 `drive.summary()["median"]`（`need_now`）；sum 仅保留给 reward 兼容。
- 项目创建证据改为 `need` 闭合，不再看 success 布尔。
- `进程和线程`：source=self，4 个阶段，closures=1，unresolved=3，abandoned。
- 这是第一条 self 项目里出现真实 need 闭合（+0.0111，噪声带已切为同尺度统计）。

## 完成样本

```text
text = 理解Skill
source = self
goals = 3
closures = 2
unresolved = 1
status = completed
```

自传有 `started` 与 `completed` 事件。第一条 source=self 项目完成。
