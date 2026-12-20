# 阶段I：B1候选补丁（记录器）临时副本验证

日期：2026-12-20晚。补丁文件：`docs/2026-12-20_stage_i_b1_candidate.patch`（未应用到仓库运行模块）。

## 做法

`tools/stage_i_b1_patch_validate.py`：
1. 把真实 `src/common/external_memory.py` 复制到临时目录；
2. 在临时目录用 `git apply --ignore-space-change --unsafe-paths` 应用B1补丁；
3. 构造Dummy attractor：uid42、mu128、scale2、`_peak_surprise=0.75`、`members=deque([ones128, zeros128])`，调用临时模块的 `ExternalMemory.append` 写临时JSONL；
4. 读回记录检查字段；追加一条旧格式记录（无members/peak）确认一起读没坏；
5. 对照：同样Dummy append到**原模块**（也写临时文件），确认基线bug。

## 结果（JSON）

```json
{
  "patched_ok": true,
  "schema_version": 2,
  "peak_saved_patched": true,
  "members_type_patched": "list",
  "members_count_patched": 2,
  "old_record_readable_alongside": true,
  "baseline_original_has_peak": false,
  "baseline_original_members": "NoneType",
  "patched_file_used": "temp copy only; repo module not modified"
}
```

- 补丁后：`_peak_surprise`保存、schema_version=2、deque成员正确转成2×128的list；旧格式记录（无peak/members）仍可读，未强制迁移旧数据。
- 基线原模块：没有`_peak_surprise`、members为None——与现网16826行问题一致，补丁确实修到点。
- 仓库 `src/common/external_memory.py` **git diff为空**（补丁未应用）；P2未因此重启/状态未动。

## 待妈妈批准后的步骤

1. 应用补丁：`git apply --ignore-space-change --whitespace=nowarn docs/2026-12-20_stage_i_b1_candidate.patch`（仓库core.autocrlf=true；普通apply可能EOL失败）；
2. 添加真实单元测试到tests（后续记录器：peak保存/deque→list/旧记录兼容），跑相关+全量测试；
3. 临时l5/影子链路验证（旧16826条不回写）；
4. 备份后安全重启P2加载新记录器（或等自然重启），监控新被折记录带peak与正确members，检查P2健康。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_i_b1_patch_validate.py
```
