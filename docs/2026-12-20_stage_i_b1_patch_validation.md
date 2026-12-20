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

## 补丁更新：代表成员上限4（避免笔记本被全量members养爆）

- 实测：当前524个有成员区若按全量members写JSON，约 **30.7MB**（均值61,461B/条、中位41,206B、最大166,681B/条含64成员）；旧16826条笔记本才45MB。B1不设上限会养出巨大笔记本。
- 因此补丁增加纯Python `_select_diverse_members(rows, max_members=4)`（medoid+最远点，与memory_research的diverse同思路），并写 `member_count`/`member_samples`/`member_sampling="diverse_top4"`；若采样异常则fallback前4。
- 更新后验证结果：
```
patched_ok true; schema_version 2; peak_saved_patched true; members_type list;
members_count_patched 2; eight_members_capped_to 4; member_samples 8;
old_record_readable_alongside true; baseline_original_has_peak false;
baseline_original_members NoneType
```
- 8成员Dummy append→4个代表成员、member_count=4/member_samples=8；2成员保持2；旧格式记录仍可读。
- 临时补丁仍**未应用**到仓库；`git apply --check --ignore-space-change`通过。cap4的JSON规模参考：早先compact r4约6.8MB/523区（峰值保存、字段略不同，量级）。

## 真实live成员形状验证（`tools/stage_i_b1_real_shadow.py`）

在临时副本应用B1补丁，把临时l5里**524个有成员的真实区域**（真实mu/scale/peak、deque成员）逐个append到临时JSONL：

- 追加/读回：**524/524**；JSONL **6,900,878B ≈ 6.58MB**（均13,170B/条）；
- peak存在524/524；members非空524/524；max成员数=4（cap4全通过）；均3.98代表/区；
- 原始成员总数12,004通过 `member_samples` 保留（max64/区）；schema_version全=2；
- 对比：如果不cap4全量members约30.7MB；cap4后6.58MB（省约4.7倍），也远小于旧16826条笔记本45MB；未来只对真正被折区写，不是所有524区每次写。
- 全程临时副本；仓库`src/common/external_memory.py`未改、P2未重启。

## 现有测试/调用方兼容性检查（只读）

- `tests/test_capacity.py`、`tests/test_fold.py` 使用临时 `ExternalMemory`，断言只涉及 `mu` 存在/质心内容、`amp`总和、记录数；**没有断言 `_peak_surprise`缺失或members=None**。
- `src/common/persist.py` 只存路径/pickle ExternalMemory（`__getstate__/__setstate__`不改）；`terrain.py`/`process_2_mind.py`只调用append/read/flush/close，不依赖旧字段缺失。
- B1补丁对无members的区域保持 `members=None`（不改变原行为）；有members时存≤4代表并记录member_count/member_samples；旧格式记录照常读取。
- 应用后仍需跑 `tests/test_fold.py`、`tests/test_capacity.py`、`tests/test_memory_research.py` 及相关回归确认。

## 待妈妈批准后的步骤

1. 应用补丁：`git apply --ignore-space-change --whitespace=nowarn docs/2026-12-20_stage_i_b1_candidate.patch`（仓库core.autocrlf=true；普通apply可能EOL失败）；
2. 添加真实单元测试到tests（后续记录器：peak保存/deque→list/旧记录兼容），跑相关+全量测试；
3. 临时l5/影子链路验证（旧16826条不回写）；
4. 备份后安全重启P2加载新记录器（或等自然重启），监控新被折记录带peak与正确members，检查P2健康。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_i_b1_patch_validate.py
```
