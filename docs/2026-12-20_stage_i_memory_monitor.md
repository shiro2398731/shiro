# 阶段I：只读记忆健康监控（2026-12-20 19:25:33）

## 用途

`tools/stage_i_memory_monitor.py`：只读复制 `data/state/l5.pkl` 到临时文件、读取 `data/memory/folded.jsonl`，输出关键指标到 `data/experiments/stage_i_memory_monitor_<timestamp>.json`（同时写latest）。不会改活状态/不写真笔记本、不改策略。后续可重复跑看是否继续丢线索、记录器是否被修好。

## 2026-12-20 19:25:33 采样

### live（只读临时l5）

- 区域 **2184**（阶段I初诊断2182；+2）
- 总步数 **1,111,093**（初诊断1,111,075；+18）
- 总成员 **12,004**（初12,001；仍超MAX_TOTAL_MEMBERS=12000）
- 有members区 **525**（初523；+2）
- 高惊讶前5%：109区中34有成员；前10%：218区中34有成员；前25%：546区中34有成员（阶段I初同样34）
- 有成员区峰值中位1.12e-12；无成员区2.40e-12（反向关系仍在）

### notebook（真实 `data/memory/folded.jsonl`，只读）

- 47,801,323 B；**16,826行**
- 唯一uid 16,797；重复uid 29
- **缺 `_peak_surprise`：16,826行**
- **`members`为None：16,826行；非空members：0行**

## 解读

1. P2在正常恢复/成长（区域/步数/成员略增，健康）；记忆研究没有阻碍她活着。
2. 但阶段I发现的核心缺口**仍然原样存在**：被折笔记本没有peak、没有members；高惊讶区绝大多数仍无members（34/218有成员，184无成员不可补）。
3. `MAX_TOTAL_MEMBERS=12000`仍被超出（12004）；成员清理会继续按recency发生（成员总数只超4，清理幅度小但机制仍在）。
4. 这说明若要让“难忘的能想起”，仍需要妈妈/设计拍板对B1（记录器补peak/schema）与其他候选动手；监控工具可以事后验证改动效果/是否又丢线索。
5. 本次采样不改任何活文件；数据文件在experiments（不入git）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_i_memory_monitor.py
```
