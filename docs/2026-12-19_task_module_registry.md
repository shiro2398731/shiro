# 任务级持久 registry（阶段 B，2026-12-19）

`src/L5_cognition/task_modules.py`：每个**内部任务头/适配器**按任务 id 存版本化目录，避免“训练结果只在一时 checkpoint 里”。

```text
data/models/tasks/<task_id>/
  current.json
  previous.json
  versions/v<timestamp>/
    manifest.json  (id, version, boundary, files sha256/bytes, metadata)
    head files...
```

能力：`register`（新版本自动把旧 current 放 previous）、`verify`（逐文件 sha256）、`load(fallback="none")`（损坏/缺失安全回退）、`rollback`（切回上一版本）、`capacity(limit=100MB)`（当前版本占用/余量/任务列表）。

测试 `tests/test_task_modules.py` 覆盖版本、回滚、容量、校验失败 fallback，通过 1/1。它与语言感受器 registry 分开：**语言信号输入存 `data/models/language`，内部任务判定头存 `data/models/tasks`**，边界不混。

下一步：给已有内部头（LCQMC/CMRC/OCNLI/新任务）保存为任务模块并报告容量；继续阶段 A 新任务。

## 已登记内部任务头（2026-12-19）

- lcqmc_internal_v1：LCQMC 哈希字符逻辑回归权重，132KB；frozen test100 85%；
- ocnli_internal_v1：OCNLI MLP512（1.3B编码器隐藏态输入），16.9MB；frozen valid99 82/99=82.8%；
- 两者 verify=True；任务容量 used 17,000,447 / 100,000,000 bytes，剩余约87.9MB。

- P2只读健康检查已接入modules：tools/p2_health.py输出language模块校验、tasks容量/余量与modules_ok；不改P2的ok语义。
