# 阶段II·第156轮 S2-153：P2维护备份/磁盘完整性只读审计——5份快照齐全649MiB、archive未变、磁盘安全（2026-12-21 12:05）

> 只读审计/测试；不改活P2/不删备份/无LLM。新增`tools/stage_ii_backup_audit.py`（输出`data/experiments/stage_ii_backup_audit.json`）与`tests/test_backup_audit.py`（2组全过）。

## 当前审计结果（12:05:40）

- `ok=true`、critical=[]、warnings=[]；snapshots=5/expected5；total_mib=648.99；disk_free_gb=19.70；archive_bytes=5,290,979,296（未变）。
- 备份明细（manifest全部存在、文件数非空）：
  - `p2_repair_20261221_1029`：19 files（含嵌套/初始备份），646.22MiB。
  - `p2_repair_20261221_1032`：10 files，0.68MiB。
  - `p2_repair_20261221_1040`：10 files，0.69MiB。
  - `p2_repair_20261221_1043`：10 files，0.69MiB。
  - `p2_repair_20261221_1046`：10 files，0.70MiB。
- 工具只读扫描`data/backups/p2_repair_20261221_*`并用`shutil.disk_usage`看磁盘，校验：5个预期快照存在、每份有manifest.json且file_count>0、总大小≥600MiB、磁盘free≥5GiB（<8GiB仅warning）、dialogue_archive.jsonl大小未变。不修改/不删除任何备份或活P2。

## 测试/边界

- 2组测试：干净快照集通过（总计≥600MiB且磁盘19.7GB无warning；7GB产生disk_free_low_warning）；坏集（少1046快照/1029缺manifest/1032空/总大小不足/archive+1B/磁盘3GB）全部报对应critical；通过。
- 边界：只查存在性/大小/文件数/manifest存在，**不校验manifest内哈希或备份内容逐字节完整**（如需内容完整性应另做离线哈希校验，当前未实现）；阈值600MiB/5GiB手选、针对本次维护；不证明P2所有健康（另有postrepair audit/observer）或StageII内驱；真实用户输入窗口仍未测；备份保留。

## P2审计（12:05:30）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.85GB、C盘free19.70GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。维护后安静基线已约1.3小时保持稳定；真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_backup_audit.py
.\.venv\Scripts\python.exe tests\test_backup_audit.py   # 2组全过
```
