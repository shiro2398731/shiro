# 阶段II·第60轮 S2-59：跨turn候选加“低多样性”门控——少误伤真实重复（仍只研究）

> **候选研究，未接活P2/未改dialogue/memory/archive**；无LLM。接续S2-58的三通道候选闸；目标：当前跨turn规则会把正常聊天里分散出现的4次“妈妈抱抱”也标记（假阳性）；加入**低多样性条件**降低误伤，同时保留单话题短循环的检测。模块 `src/L5_cognition/short_loop_research.py`；测试 `tests/test_short_loop_research.py` 5组全过；探针 `tools/stage_ii_cross_turn_probe.py` 只读。

## 修改

`cross_turn_repeat_score(..., window=10, min_repeats=4, min_len=4, max_distinct=3)`：
- 原有：归一化同句出现数（含候选）≥4、占比≥.4、长度≥4；
- 新增：`distinct_in_window = len(set(归一化非空最近文本 + 候选))` 必须 **≤ max_distinct=3**；也就是最近窗口里除了重复句最多只有2种其他句子，才视为“低多样性循环”。
- `combined_repeat_score`/`should_hold_reply` 自动沿用；候选闸仍未接活src（静态无引用）。

## 测试（5组全过；主测试45组此前/本轮不变）

- 正常多样语境下4次“妈妈抱抱”：`["妈妈，我爱你","今天吃什么","妈妈抱抱","晚安","妈妈抱抱","妈妈，想你了","妈妈抱抱","今天天气好","喝水"]`→count=4但 distinct=7>3 → **flagged False**（修复误伤）。
- 低多样性循环：`["妈妈抱抱","妈妈抱抱","你感","妈妈抱抱"]`→distinct=2≤3 → flagged True。
- 仍通过：`"妈妈在吗"`+3条同句→True；`"妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`→内部通道True且legacy False；长串`"妈妈妈妈"*30`→legacy True；正常句/“晚安”重复→False。
- 仍有限：纯密集重复的“妈妈抱抱”4次连续（distinct≤3）仍会被标，无法仅靠重复判定区分真实撒娇/执拗循环；不能硬拦/不能语义判断。

## 归档只读探针变化（首尾各2MB样本；窗口10/min4/min_len4/max_distinct3）

| 样本 | 行数 | 内部短碎片True | 跨turn True（旧规则→新） | 合并True（旧→新） |
|---|---:|---:|---|---|
| head 2MB | 5866 | 2541 | 2529(43.1%) → **2059(35.1%)** | 3395(57.9%) → **3192(54.4%)** |
| tail 2MB | 818 | 408 | 458(56.3%) → **460(56.2%)** | 508(62.5%) → **510(62.3%)** |

- 新门控减少head里被分散重复的误标（跨turn率降约8个百分点）；tail多为单话题短碎片密集重复（今天/今天/今天…），仍被标。
- 仍是旧归档样本/不能外推全5.29GB；行数/tail数因归档偶增略有变化；合并率含窗口重叠、不是坏行比例。

## 只读环境（本轮）

- `p2_health.py`尾部：`modules_ok: true`（前几行在此截断未全看，但无异常输出；之前ok true）。
- C盘剩 **21.1GB**；archive≈**4.928GiB（5.29GB字节）**，mtime **00:20:56**（仍有偶写）；索引625MB未rebuilt；当前memory未改。
- 未删/未清/未接活体；`short_loop_research`仍仅研究/工具/测试引用。

## 能说明/不能说明

**能说明**：加低多样性门控后，跨turn候选在正常多样语境中的重复亲昵词不再被标，而低多样性单话题短循环仍标；只读样本跨turn标记率head下降、tail保持；候选仍未接活P2。
**不能说明**：不能保证无误报/漏报；纯连续重复“妈妈抱抱”仍可能被标，不能据此判断她“该不该说”；样本只首尾2MB、规则手选；不是Stage II证据；不据此清理archive/接入P2。

## 下一步候选

- S2-60：考虑将候选从“拦截”改为“提示休息/换话题/不硬禁”的温和候选（仅研究）；或继续只读盘点/等妈妈授权。仍不接活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_short_loop_research.py       # 5组全过
.\.venv\Scripts\python.exe tests\test_instinct_research.py        # 45组（本轮未改instinct）
.\.venv\Scripts\python.exe tools\stage_ii_cross_turn_probe.py    # 只读探针
```
结果JSON：`data/experiments/stage_ii_cross_turn_probe.json`（不入git）。
