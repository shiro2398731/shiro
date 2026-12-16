# HANDOFF — 当前交接

## 现状

```text
build = r301
P2 = healthy
active = 早点记住 (source=memory)
project = {}
project_gate = no_allowed_source
goal_total = 2715
errors = 0
```

```text
项目历史 16：完成 3 / 放弃 13 / 18.8%
主题 10，旧自述污染 0
阶段 49，阶段成功率 10.2%
来源：unknown 4 / input 3 / self 9
```

最近 50 个目标来源全部是 memory。项目为空是规则生效，不是漏建。

## 真实输入项目

```text
text = 好好睡觉
source = input
goals = 3
stages = 3
status = abandoned
```

`向目标前进`：3 阶段，completed；自传 started + completed。

## 主要文件

- `src/runtime/process_2_mind.py`：P2 主循环、项目事件、input 桥读取；
- `src/L5_cognition/framework/dialogue.py`：DialogueMemory、目标来源、项目、阶段、预设；
- `tools/feed_input.py`：真实输入入口；
- `tools/project_stats.py` / `goal_sources.py` / `project_audit.py` / `p2_health.py`；
- `tools/evening_acceptance.py` / `evening_report.py`；
- `tools/soak_watch.py` / `soak_summary.py`；
- `tools/run_suite.py`：全量测试。

## 运行方式

```powershell
.\.venv\Scripts\python.exe tools\run_suite.py
.\.venv\Scripts\python.exe tools\p2_health.py
.\.venv\Scripts\python.exe tools\project_audit.py
.\.venv\Scripts\python.exe tools\evening_acceptance.py
.\.venv\Scripts\python.exe tools\feed_input.py "主题"
```

## 已知状态

- 全量测试通过；P2 build r301；
- `autobiography.jsonl` 中 `早点睡` 有重复 abandoned 事件，当前代码已按事件键去重；
- keeper 管理的 P2 持锁时，手动 P2 会等待 20 秒后退出；
- soak watcher 会随运行环境停止，live health/audit 是主证据；
- 仓库有 3 个未跟踪文件：`tools/learned_policy_diverse.py`、`learned_policy_holdout.py`、`learned_policy_probe.py`。

## 下一步

1. 让 `source=input/concern/self` 项目完成一次；
2. 积累真实来源样本；
3. 清理重复事件；
4. 统一 keeper/手动重启入口。
