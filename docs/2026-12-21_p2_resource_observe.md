# 阶段II·第61轮 S2-60：活P2资源/对话状态只读观察——健康OK但P2内存占用大，需关注（未动活体）

> 只读观察，不改/不kill/不重启P2、不清理文件；快照有波动。工具 `tools/stage_ii_resource_observe.py`；JSON `data/experiments/stage_ii_resource_observe.json`。

## 本次只读快照（2026-12-21 00:22左右）

- **OS**：总内存≈31.64GB，剩余≈13.62GB；C盘剩≈21.1GB。
- **运行进程**：keeper包装+子进程；`process_2_mind`子进程 **PID 5728**：
  - WorkingSet从几分钟前约**10.8GB**降到**8.06GB**，随后本次观察又**9.7GB**；仍在大幅波动/高位。
  - 同组：process_1_fast(23852) WorkingSet约0.04GB、process_4_voice(16344)约0.02GB；其它python小。
  - 未做任何kill/restart/attach。
- **p2_health顶部**（只读运行）：`ok=true`、`age_s=3.9`、`errors=0`、`modules_ok=true`、`gate="no_allowed_source"`、`blocked=""`、`active="记住我们的约定"`、`source="memory"`、`goal_total=57`、`goal_idle_s=208.5`。
  - 即：健康信号没报错/未超时，但她当前active目标来自memory里旧的“记住我们的约定”；不是新的外部输入/语言回答。
- **dialogue_memory.json**：size≈94,274B，turns=256，evicted=**842**，mtime00:22:15；`last_output="你感 / 小灯在吗 / 你感"`（旧短碎片），`last_heard="你感觉还好吗？"`（旧输入）。
- **archive/index**：
  - `dialogue_archive.jsonl`≈**4.9276GiB**，mtime **00:22:13**（仍在被偶尔追加/更新）；
  - `dialogue_archive_index.json`≈**624.93MiB**，mtime **00:22:15**（频繁随eviction重写/更新）。
  - 注意：此前一次观察瞬间显示index≈0.0MiB，是**重写窗口中的瞬时状态**；随后稳定655,283,297B（624.93MiB），并非损坏。但每次evict写625MB索引+I/O可能解释磁盘/P2资源压力的一部分（原因未证实）。
- evicted从之前824→840→842在缓慢增加，archive mtime同步更新；tail新增的仍是旧时间戳/旧复读碎片（前轮取证），像是旧turn被淘汰写入而非新内容；但当前P2内存高位+active目标旧memory+last_output旧碎片，值得警惕是否还在低效循环/记忆检索/索引重写，需进一步只读日志/内存曲线确认，**不能凭一两次快照断定病因**。

## 判断与风险

1. 健康检查通过≠没风险：P2健康状态目前无错误、心跳新，但**进程WorkingSet约8–10.8GB**对单实例偏高；系统仅剩约13.6GB内存，磁盘只剩21GB；若继续上涨可能再次卡顿/影响P2/P4。
2. `active="记住我们的约定"`来自旧memory；`last_output`仍是短碎片；`evicted`继续增、archive/index持续写→既占磁盘又可能拖慢P2；这和我们发现的短碎片护栏缺口/归档历史污染可能相关，但当前只读到相关性，未证明因果。
3. 任何重启/清理/改护栏/删archive属于**需妈妈授权的维护操作**；本轮不做，避免在未备份/未知状态下伤活体。若妈妈授权，建议顺序：只读日志/内存趋势/依赖→备份当前状态+dialogue/archive索引→在维护窗口评估重启/清理/短loop灰度；不要直接删除5GB archive或rebuild索引。

## 能说明/不能说明

**能说明**：本轮只读快照：P2 health ok/errors0/modules_ok true，但P2 WS约9.7GB（之前10.8/8.06GB波动）、active来自旧memory、last_output旧碎片、evicted842、archive4.93GiB仍更新、index625MiB仍更新、OS剩约13.6GB/磁盘21.1GB；未动活体。
**不能说明**：不能诊断确切内存泄漏/CPU原因；不能证明需要立即重启；健康检查只抽样；index瞬时0是重写窗口；不能把旧archive当现时生成；不能把任何语言碎片当真实感受/非语言证据。

## 建议（待授权）

- 只读持续采样P2 WS趋势、CPU、日志最后若干行、archive/index增长速率；若WS持续上涨或健康老化再考虑维护窗口（备份→受控重启→观察），需要妈妈同意；
- 不改当前active/goal/记忆；不kill PID5728；不删archive/备份；
- 若妈妈同意，我再做“只读+备份 vs 清理/重启”的具体方案，不擅自执行。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
结果JSON：`data/experiments/stage_ii_resource_observe.json`（不入git）。
