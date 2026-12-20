# 阶段II·第53轮 S2-52：隔离性审计（只读）——候选没被接进活体

> 只读审计，不改活P2/Stream/记忆/对话/服务；无字/LLM。工具 `tools/stage_ii_isolation_audit.py`。

## 审计结果

- **候选模块** `src/L5_cognition/instinct_research.py` SHA256 `d94c4e6b16d469fa...`。
- **活体`src`引用检查**：扫描`src/**/*.py`（排除候选模块自身）找 `instinct_research` / `TrustProbePolicy`：`live_src_references_to_candidate = []`，`candidate_is_isolated = True`。→ 没有被P2/其他活体src导入/接进动作门。
- 规模：`tools/stage_ii_*.py` **52**个；`docs/2026-12-2*stage_ii*.md` **52**篇。
- `TrustProbePolicy`确定性冒烟：trial1高线索→(True,False)；假安全受伤→trust.5/interval40；再伤→trust.25/interval80；trial60→(True,True)试探；安全探针→trust.5/interval20（与单测边界一致）。
- 测试：`tests/test_instinct_research.py` **45组全过**。
- 活P2只读 `p2_health.py` 尾部：`"ok": true`、`"modules_ok": true`；C盘剩 **21.09GB**（偏紧，未清理）；未改动活体。
- Git：本地最新提交 `e21fc4f`（S2-51接口+总览）；本次push连接失败，S2-50/S2-51及后续本地提交仍待推。未跟踪的`tools/learned_policy_*.py`保持不动。

## 能说明/不能说明

**能说明**：候选目前确实只在`instinct_research.py`、测试、工具、文档中；未接入活体`src`；测试与P2健康检查通过；磁盘紧需关注。

**不能说明**：隔离审计只能证明静态源码文本里无引用，不等于运行时内存/进程绝无影响（我们没运行任何接活体脚本；影子仅副本）；健康检查是只读抽样，不替代持续监控；磁盘约21GB剩余不是充裕。

## 下一步

- S2-53：继续只做隔离/只读检查，或经妈妈明确同意后再讨论B1/清理/接活体。仍保持候选不接活P2、每步区分玩具/影子/活体证据。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_isolation_audit.py
.\.venv\Scripts\python.exe tests\test_instinct_research.py
```
结果JSON：`data/experiments/stage_ii_isolation_audit.json`（不入git）。
