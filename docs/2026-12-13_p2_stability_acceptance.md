# P2 稳定性验收

## 单实例与交接

- `data/state/p2.lock` 由真实解释器持有；第二个 P2 重试 20 秒后退出；
- 新 build 写 `data/state/p2.reload_request`；
- 旧 P2 发现 build 变化后保存 dialogue/status 并退出；
- 新 P2 接手，删除请求。

## 看护

`tools/keeper.py` 按心跳看护 P1/P2/P3/P4。
全量测试使用 `data/state/suite.lock` 与 `keeper.hold`，测试期间暂停看护。

## 健康检查

`tools/p2_health.py` 报告：

```text
status 年龄 / build / active / source / project / gate / blocked / goal_total / errors
```

`tools/project_audit.py` 检查项目来源、预设项目、gate 状态与目标状态矛盾。

## 当前

```text
build = r299
P2 = healthy
project = {}
gate = no_allowed_source
errors = 0
```

## 验证

- 全量套件 `python tools/run_suite.py` 通过；
- 健康与审计工具可独立运行；
- P2 重启后状态与项目历史保留。

## 已知运行注意

- keeper 持有 P2 时，手动 P2 会等待锁后退出；
- soak watcher 在部分环境会停止写 tick；live health/audit 是主证据。
