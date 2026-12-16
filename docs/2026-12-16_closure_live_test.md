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
