# 阶段II·第70轮 S2-69：授权后维护只读预检包（不执行任何P2操作）+ 当前状态（WS再达12.26GB）

> **只读预检**；不kill/不restart/不建keeper.hold/不改代码/清文件/改goal；无LLM。工具 `tools/stage_ii_maintenance_preflight.py`；JSON `data/experiments/stage_ii_maintenance_preflight.json`。任何维护都等妈妈明确授权。

## 只读预检结果（2026-12-21 00:31:34）

- P2子进程PID5728（ppid18692，process_2_mind）；**WorkingSet 12.26GB**；OS总31.64GB、可用 **8.13GB**；C盘free21.08GB。
- `p2_health`：ok true、age5.8s、errors0、modules_ok true、gate=no_allowed_source、blocked空；**active="长超长超"**（source=memory；前轮active是“记住我们的约定”——**旧memory碎片目标又换了一个**）、goal_total58、goal_idle56.1s。
- `dialogue_memory`：94,464B、turns256、**evicted871**（前轮856→858→861→871），last_output=`"妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`，last_heard=`"你感觉还好吗？"`，mtime00:31:24。
- `keeper_hold_exists=False`；P2/P4心跳新。
- 00022831日的小快照备份manifest校验：5个已复制文件（l5.pkl/dialogue_memory/dialogue_status/P2.heartbeat/keeper.jsonl）的副本存在且hash匹配=**全部True**；1.35GB pre_cap、625MB index、5GB archive未复制（manifest记录未复制及hash）。
- 结合00:31:24快照（WS2.4GB/free19.33GB）→几秒后WS12.26GB/free8.13GB，**振荡仍在持续**；active旧memory碎片循环（“长超长超”等）仍存在；evicted继续增长；health仍绿。

## 预检输出中的授权后建议步骤（仅文本，未执行）

1. 核对当前唯一P2实例/keeper.hold机制与恢复；**未授权不创建/不删除hold/不kill**。
2. 备份关键小状态+校验（已做一份00:28:31快照；如需完整state/archive/index另需磁盘规划/授权）。
3. 在授权维护窗口内受控重启/停止或代码修补（需具体方案+备份+回滚）；不删任何东西除非单独授权。
4. 修复后只读观察active goal/recalls/evicted/index writes/WS/last_output/health；确认是否脱离旧memory循环。
5. 恢复稳定后才评估短loop候选只记录灰度/索引节流候选/archive轮转；都需评审+测试+备份+回滚。

**本轮明确未做/未授权**：kill/restart P2、建/删keeper.hold、改`dialogue.py`或任何live code、改active goal/memory、删/轮转archive/logs/backups、rebuild archive index、接short-loop guard/index节流候选到活体/无LLM。

## 当前仍建议（待妈妈授权）

- 只读继续短间隔采样；警戒线：WS≥16GB或OS可用≤4GB或health异常/心跳陈旧则报告并等决定；当前本轮已见12.26GB/free8.13GB、历史peak14.23GB/free6.31GB，离线很近。
- 再次强调旧memory/archive召回循环（active goal从旧memory碎片变化）是行为/记忆层问题，不是单靠索引节流就能全修；索引节流候选(S2-68)只是降低每evict625MB重写内存/IO尖峰。
- 若妈妈只授权只读，我就继续只读观察记录；不擅动活体。

## 能说明/不能说明

**能说明**：00:31:34只读预检数字、backup hash校验全部True、keeper_hold不存在、WS12.26GB/free8.13GB、active旧memory碎片换为“长超长超”、evicted871、health ok；未做任何维护操作；测试instinct45+short_loop5+index-policy3全过。
**不能说明**：不能保证维护步骤立即解决内存/循环；未做profile确诊；health ok≠没问题；预检不是授权；不能把旧碎片当语言理解/感受/Stage II证据；任何接活/重启/清理/改代码都要妈妈明确授权。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_maintenance_preflight.py
```
结果JSON：`data/experiments/stage_ii_maintenance_preflight.json`（不入git）。
