# 阶段II·第66轮 S2-65：keeper守护/重启机制只读确认 + 当前P2资源复查（未动活体）

> 只读读keeper日志/代码关键点、heartbeat和快照；不改/不kill/不restart/不建hold；无LLM。工具 `tools/stage_ii_keeper_status.py`；JSON `data/experiments/stage_ii_keeper_status.json`。

## keeper/守护只读事实

- `data/logs/keeper.jsonl`最后事件：
  - 2026-12-20T17:08–21:14多次`held`（维护/测试期间keeper.hold暂停重启，tags P1/P2/P3/P4）；
  - **2026-12-20T22:11:16 `started` tag=P2 pid=18692 fails=1 stale_s=34.8；22:11:21 `recovered` age=3.9**。之后日志无新重启事件（到本轮00:27；当前子进程PID5728是18692的孩子）。
- `tools/keeper.py`：有`keeper.hold`暂停重启门（`data/state/keeper.hold`）；watcher监控heartbeat/端口，崩溃/stale会重启，`--fail-limit`防连环崩溃。**只读扫描未看到keeper按WorkingSet/内存自动kill或重启的机制**（`keeper_mentions_memory_or_workingset=false`；具体逻辑未逐行审查）。
- `keeper_has_hold_gate=True`；当前`keeper_hold_exists=False`（工具结果）；P2/P4心跳在00:27点仍新（P2/P4约age1–10s）。
- 结论：keeper只在她死/心跳陈旧时兜底；当前health ok/心跳新→**keeper不会处理WS锯齿尖峰/旧memory活跃循环**；若要维护/受控重启，必须经授权并了解hold/重启流程；本轮不创建hold/不kill/不写。

## 当前P2资源快照（00:27:32，只读资源观察）

- P2 PID5728 WorkingSet **6.11GB**（前几轮1.37–14.23GB锯齿）；OS可用14.55GB（总31.64GB）；C盘free21.1GB。
- `p2_health`：ok true/age10.1s/errors0/modules_ok true；active=`记住我们的约定`/source=memory/goal_total57/goal_idle511.1s；gate no_allowed_source/blocked空。
- `dialogue_memory`：94,075B，turns256，**evicted858**，last_output=`"你感 / 小灯在吗 / 你感"`，last_heard=`"你感觉还好吗？"`，mtime00:27:18。
- 与S2-62/63/64一致：旧memory/archive召回循环、短碎片来回、ws剧烈抖动；health ok但不代表资源/行为正常。
- 测试：instinct45组、short_loop5组全过。未动P2/PID/文件；未清理/未接guard/无LLM。

## 建议（待妈妈授权）

- 若授权维护：先确认`keeper.hold`创建/删除与恢复流程（防止在维护时被keeper拉起或反之），备份关键状态，再决定受控重启/清除旧active goal/索引重建；不要只kill PID5728（keeper可能拉起/或hold逻辑需正确）；不直接删5GB archive。
- 若只能只读：继续采样WS/OS free/health/status active/evicted；WS≥16GB/OS free≤4GB/health坏时立即报；目前WS峰14.23/free6.31，尚在观察。

## 能说明/不能说明

**能说明**：keeper日志最后P2重启22:11:16/恢复22:11:21；当前无新重启；keeper具有hold门且未见按内存WS处理；当前P2 WS6.11GB/OS free14.55GB/evicted858/active旧memory/短碎片；未操作活体/测试通过。
**不能说明**：未完整读keeper全部逻辑，不保证它对其它异常无动作；当前health/心跳只读抽样不替代持续监测；内存尖峰原因与最终后果未确诊；旧memory碎片不是情感/语言理解/StageII证据；不据此擅自维护。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_keeper_status.py
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
