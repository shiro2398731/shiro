# 内驱与奖励审计（2026-12-16）

## 结论

当前系统只有一个标量 `reward`，但它同时承担了五种用途：
学习信号、成功判定、项目进度、行动偏置、记忆强化。
这不是她的内驱，是设计者的记分器。

## 1. 写入

```text
P2 outcome probe
  reward = (before_tension - after_tension) / max(1, abs(before_tension))
  写入 goal.reward

DialogueMemory.settle_goal
  goal.success = reward >= 0.001
  goal_streak 更新
  action_prior[action].success 累加
  project.progress += reward
  project.stages += {text, success, reward, t}

CognitiveCycle
  values.observe(action, reward)   # L5 行动价值
```

## 2. 读取

| 消费者 | 用 reward 做什么 | 问题 |
|---|---|---|
| `goal.success` | 决定目标结束/重试、streak | 把相对张力变化当“做成了” |
| `project.progress` | 累加 reward，>=0.002 完成 | 设计者分数线，不是需要解决 |
| `project.successes/failures` | 3 成功完成、3 失败放弃 | 学习信号直接变成项目状态 |
| `action_prior` | success 率选行动 | 探索被成功标签压扁 |
| `memory_outcomes` | mean reward 记“回忆之后怎样” | 记忆价值被同一个标量绑定 |
| L5 `action_values` | `observe(action, reward)` | 与 dialogue 的 action_prior 重复计分 |
| 自传/自我叙事 | “我做完了/我放弃了” | 完成条件不是需要闭合 |

## 3. 尺度漂移

最近：

```text
before_tension 从几百 → 25,000+
reward = 张力变化 / abs(before)
同样的绝对改善，在 before 大时被压小
最近 32 个目标：0 次成功
```

这不是她“能力差”，是分母随历史张力增长，学习信号和完成判定一起失真。
self 项目 9 条全部 abandoned，不能靠降低 0.001 阈值解决。

## 4. 目标结构（建议）

```text
need          需要/张力/好奇：提出目标，不结算分数
prediction    预测误差/显著性：只更新行动倾向
closure       需要是否解决：决定目标闭合
project       多次 closure 或需要持续存在：决定项目继续/结束
```

具体拆分：

- `goal.reward` 保留为兼容字段，不再成为唯一真相；
- 新增 `goal.need_before` / `need_after` / `need_resolved`；
- 新增 `goal.prediction_error`，只给学习用；
- 目标闭合看 `need_resolved`，不看 reward 阈值；
- 项目完成看需要闭合次数或需要整体恢复，不看 progress 分数线；
- `action_prior` 用预测误差/显著性更新，不用 success 布尔；
- `memory_outcomes` 的均值保留，但命名上是“结果效价”，不是奖励。

## 5. 兼容

旧数据可能有：

```text
goal.reward / goal.success
project.progress / project.successes / project.failures
```

读取时保留，写入新字段；旧目标不回填、不重算、不伪造完成。

## 6. 下一步

1. 给 `DialogueMemory` 增加 need/closure 字段与读取兼容；
2. `settle_goal` 分开三件事：预测误差、需要闭合、项目阶段；
3. 项目完成改由 closure 计数/需要恢复决定；
4. 用历史项目做只读回放，验证旧数据不崩。

## 7. 兼容层（已实现）

`start_goal` / `settle_goal` 现在同时写入：

```
need_before / need_after / need_delta
prediction_error
need_resolved
```

旧的 `reward` / `success` 继续保留用于读取和兼容。项目阶段开始写 `need_resolved`；项目完成改用 `closures >= 2`，放弃改用 `unresolved >= 3`，`progress` 只作展示，不再决定完成。旧阶段没有 `need_resolved` 时回退 `success`；历史项目不重算。

稳定闭合：`need_tolerance` 取最近 20 个目标 `need_delta` 绝对值的中位数的一半；只有改善大于该噪声带才记 `need_resolved`。

## 8. 学习层（已切换）

`action_prior` 保留 `success` 兼容字段，并新增 `error_sum` / `mean_error`；P2 行动偏置改用 `best_error_action`，选择平均预测误差最低且为负的动作，不再看 success 率。

## 9. 学习层全部切换

- `CognitiveCycle` 改用 `values.observe_error(action, prediction_error)`；
- `memory_outcomes` 新增 `error_sum` / `mean_error`；
- P2 回忆行动值改读 `memory_error_value` / `best_memory_error_action`，并把误差取负后交给 stream；
- `reward` / `success` 仍写入，供旧数据与兼容字段读取。
