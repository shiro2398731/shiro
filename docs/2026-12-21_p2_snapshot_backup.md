# 阶段II·第67轮 S2-66：P2小状态只读快照备份（为可能的维护窗口留一份安全副本；不动活体）

> 只读源文件复制到实验目录；不写/不kill/不重启/不删活文件；无LLM。新工具 `tools/stage_ii_p2_snapshot_backup.py`；快照目录 `data/experiments/p2_watch_backup_20261221_002831/`（不入git）。

## 备份内容/哈希（复制前后源文件哈希一致）

| 源文件 | 大小 | SHA256 | 是否复制 |
|---|---:|---|---|
| data/state/l5.pkl | 20,885,028B（19.92MiB） | 463ca2767eed3a8237f40834b46cd672117adc2c91d71b3ea3b959da18f4792d | 是（副本`data__state__l5.pkl`） |
| data/state/dialogue_memory.json | 94,200B | c5f2379c18413ef9e683eaf926ad40fbdf949ba85db735d47f45a3cf3ba3c51f | 是 |
| data/state/dialogue_status.json | 3,512B | b93f50a9cb387d4272b00f13753cacc8cf5f8e46e1d62b64ca7ea57626149a37 | 是 |
| data/logs/P2.heartbeat | 32B | 892ff02f3d2232a908d166232476a63ece7f43dd2d759f6570d4e6d392e278e8 | 是 |
| data/logs/keeper.jsonl | 223,820B | fc9208f6738f42d3ca70d513cb1dd9dfc29466ccde02b30474982d958c29241e | 是 |
| data/state/dialogue_memory.pre_cap_20261220_192034.json | 1,412,571,541B（1.35GB） | 1173c2be2422fe1eda737f1381613dc741f85d464fce53a676a4cce94e5b547c | 否（仅哈希；>200MB不复制） |
| data/state/dialogue_archive_index.json | 655,283,297B（625MB） | 58d002b6dfb12d76866d7d57befd55b10e48c67d9b3235d133643fb1fc19c284 | 否（仅哈希） |
| data/state/dialogue_archive.jsonl | 5.29GB | 未哈希/未复制（>200MB；避免长IO/占磁盘） | 否 |

- manifest `data/experiments/p2_watch_backup_20261221_002831/manifest.json`记录了每个源文件的size、sha256_before/after、unchanged、副本sha256；所有复制源hash前后一致。
- 这是**轻量只读副本**，不是完整状态备份：不含5GB archive/625MB index/1.35GB旧backup；P2同时可能在写state，复制瞬间只保证源前后hash一致，不保证快照跨文件原子一致。不能直接拿去做活体回滚（需按维护流程确认）；仅作为意外时保留的小安全副本。
- 当前C盘free21.1GB，小快照约21MB可忽略；archive/index未复制以免磁盘更紧。

## 当前状态（备份时/前一轮只读）

- 00:27:32资源观察：P2 PID5728 WS6.11GB，OSfree14.55GB；00:28:21复查WS6.76GB，OSfree14.19GB；health ok age1.4 errors0 modules_ok true active=记住我们的约定(source memory) goal_idle569.4 evicted861；last_output在旧碎片间变（“妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感”/“你感 / 小灯在吗 / 你感”）；archive/index仍更新。
- S2-62/63曾见WS峰值14.23GB/free6.31GB；keeper只兜底死/stale，不管WS尖峰；仍未擅动。
- 测试：instinct45组+short_loop5组全过。未改P2/未kill/未restart/未清archive/未rebuild/未接guard/无LLM。

## 能说明/不能说明

**能说明**：小文件复制到实验备份目录成功，源哈希前后一致，manifest可核对；未写活体；给出了关键memory/status/l5/keeper小快照路径与hash。
**不能说明**：不是完整备份/不是原子快照/不能直接回滚；不含5GB archive/index；不能说明P2内存循环原因已解决；不是StageII证据；任何维护/重启/清理仍需妈妈授权。

## 下一步

- 若妈妈授权维护可先核对这份manifest和新备份；否则继续只读采样WS/health/status/evicted，不操作活体。
