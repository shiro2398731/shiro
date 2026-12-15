# 仓库与运行分支

## 目录

```text
src/L0_substrate/      L0 基质
src/L3_memory/         L3 记忆
src/L4_drive/          L4 驱动
src/L5_cognition/      L5 认知与对话/项目
src/L6_expression/     L6 表达
src/L7_lifecycle/      L7 生命周期
src/L8_identity/       L8 身份
src/runtime/           P1–P4 进程
tools/                 运行、审计、统计、报告、输入桥
tests/                 单元与集成测试
docs/                  当前文档与日期记录
data/                  运行时状态（gitignore）
```

## 运行

```text
P1 快层      5561
P2 心智      5562
P3 生命      5563
P4 表达      5560
```

`tools/keeper.py` 看护。P2 单实例锁 `data/state/p2.lock`；新 build 通过
`data/state/p2.reload_request` 交接。默认 B 模式，输入不强制回复。

## 分支与数据

- 当前分支：`alice-from-main`；
- 运行时状态：`data/state/`（`dialogue_memory.json`、`dialogue_status.json`、
  `autobiography.jsonl`、`soak_watch.jsonl` 等）；
- 日志：`data/logs/`；
- 数据不进仓库，代码与文档进仓库。

## 测试纪律

```powershell
.\.venv\Scripts\python.exe tools\run_suite.py
```

测试期间 `keeper.hold` 暂停看护，避免停掉正在运行的心跳。
离线副本实验只用于机制验证，不替代 live 观测。
