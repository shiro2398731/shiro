# 阶段II·第54轮 S2-53：只读磁盘/数据盘点——大文件与待授权清理候选（未删除任何东西）

> 只读盘点，不改/不删/不轮转任何活文件；不改活P2；数字是采样快照。工具 `tools/stage_ii_disk_inventory.py`，结果JSON在`data/experiments/stage_ii_disk_inventory.json`。

## 磁盘/数据总览

- C盘：total≈952.68GB，used≈931.58GB，**free≈21.10GB**（仍紧）。
- `data/`：**19.05GB**，共2537个文件。
- `data/`大目录：`data/state` **9.49GB**；`data/logs` 3.46GB；`data/output` 2.81GB；`data/models` 1.50GB；`data/experience` 0.39GB；`data/eval` 0.46GB；`data/memory` 0.08GB；旧备份目录state_backup_20261105各~0.07–0.08GB。

## 最大文件（只读快照）

| 文件 | 大小 | 最后修改 | 说明 |
|---|---:|---|---|
| `data/state/dialogue_archive.jsonl` | **5045.81MB（5.29GB实测）** | 00:15:15（实际末条时间戳2026-12-20T15:49 UTC） | 巨大对话归档；末几条仍是旧的“妈妈 / 妈在 / 你感”式复读；2秒内大小未变（采样期间未增长） |
| `data/logs/P4.log` | 2909.82MB | 2026-12-20 22:56:51 | P4日志，旧账 |
| `data/state/dialogue_memory.pre_cap_20261220_192034.json` | 1347.13MB | 2026-12-20 19:17 | 事故前`dialogue_memory`备份（待授权是否保留/压缩） |
| `data/state/dialogue_archive_index.json` | 624.93MB | 2026-12-21 00:15:18 | 归档索引，较大 |
| `data/output/utterances-20261219.jsonl` | 1239.31MB | 2026-12-19 21:02 | 旧输出（大量复读） |
| `data/output/utterances-20261220.jsonl` | 1165.88MB | 2026-12-20 22:50 | 旧输出（大量复读） |
| `data/models/qwen2.5-1.5b-instruct-q4_k_m.gguf` | 1065.56MB | 2026-11-29 | 语言模型权重（运行所需？勿擅删） |
| `data/logs/P2.r327f.log` | 500.05MB | 2026-12-20 19:13 | 旧P2日志 |
| `data/models/qwen2.5-0.5b-instruct-q4_k_m.gguf` | 468.64MB | 2026-11-29 | 模型权重 |
| `data/experience/ledger.jsonl` | 394.51MB | — | 经历流水，谨慎 |

（完整top30与所有output候选在JSON。）

## 观察/风险

- `dialogue_archive.jsonl` 5.29GB极大，末条时间为复读期；只读尾部样本显示大量重复碎片；本次2秒检查未增长，但**历史体量已占大块磁盘**，应作为重要待授权处理项（归档/压缩/截断/重建？需先查是否有程序仍依赖并备份）。不要擅自删除：可能被P2/P4或归档审计依赖。
- 旧`utterances-20261219/20.jsonl`合计约2.4GB、P4.log2.9GB、事故备份1.35GB、archive5425MB、index625MB：这些是主要可回收空间候选，但都要经妈妈明确授权，先做只读依赖检查＋备份保留策略；模型权重/活state/记忆/经历流水不应误删。
- `dialogue_memory.json`本身之前已修复到~85KB；大的是archive和backup，不是当前dialogue_memory。
- 活P2 health只读检查（本轮/前轮）：ok/modules_ok true；没有运行接活体候选/清理脚本；未动`learned_policy_*.py`。

## 建议（待授权，不执行）

1. 只读确认：哪些进程/工具还在读`dialogue_archive.jsonl`、`P4.log`、旧`utterances`；确认`dialogue_archive_index.json`与archive是否成对；备份当前关键状态。
2. 经妈妈同意后再选择最小动作：压缩/轮转旧日志、归档/截断历史复读archive、保留必要备份（注意`old backup` maybe事故证据，先不删）。
3. 监控/护栏：archive 5GB说明历史上存在重复输出被归档；需检查P4/P2是否仍会把复读碎片写入archive（本次2s未增长，但不等于不会）。这是P2稳定性/磁盘风险，不只是清理问题。

## 能说明/不能说明

**能说明**：只读盘点得到当前磁盘/文件迅速快照；识别出主要大文件与待授权候选；确认本轮未删/未改任何活文件；archive末尾为复读碎片且本次2秒未增长。
**不能说明**：不能证明archive已安全可删/不再增长；不能替代依赖/内容审计；P2 health只读抽样；未授权不处理。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_disk_inventory.py
```
结果JSON：`data/experiments/stage_ii_disk_inventory.json`（不入git）。
