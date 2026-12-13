# P2 稳定性验收（2026-12-13）

## 1. 锁等待与 build 接管

- 第二实例获取锁失败时，每 0.5s 重试，最多 20s。
- 同时写 `data/state/p2.reload_request`，带新 build。
- 旧实例每轮检查请求；build 不同则保存 dialogue/status，退出。
- live 验证：旧 r272 日志 `reload requested by newer build; exiting for handoff`；新 r273 获取锁，status build=r273，request 文件已删除。
- 单元：reload build mismatch 1/1。

## 2. 跨重启连续

- 项目 started/completed/abandoned 事件已在 autobiography.jsonl。
- completed 与 started 可在同一结算同时写入。
- 自述：我在把…做成 / 我把…做完了 / 我放弃了…。

## 3. 完成率与主题样本

- 主题：晚安呀、妈妈抱抱、早点睡。
- live 完成：妈妈抱抱 goals=3 successes=2 failures=1 progress≈0.00948。
- 成功门槛 0.1%；项目至少 2 个目标，净进度 >=0.002 完成。

## 4. 测试

- 全量 152/152。
- 最新 build r273。
