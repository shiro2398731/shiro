# 阶段II·第58轮 S2-57：跨turn短句复读检测候选（只研究，不接活P2）

> **候选研究，未接活P2/未改DialogueMemory/spoke/归档**；无LLM。继S2-56单条短碎片检测，补上跨turn重复（单条可能看起来正常，如“妈妈在吗”在切片里出现607次）。模块 `src/L5_cognition/short_loop_research.py`；测试 `tests/test_short_loop_research.py` 4组全过；只读探针 `tools/stage_ii_cross_turn_probe.py`。

## 候选函数

- `normalize_reply(text)`：去首尾、去空白/`/`/标点/引号，转小写。
- `cross_turn_repeat_score(text, recent_texts, window=10, min_repeats=4, min_len=4)`：
  - 取最近window条前文；统计与候选归一化后相同的条数`same`，`count=same+1`（包含候选本身），`ratio=count/(len(hist)+1)`；
  - **仅当**归一化长度≥min_len(4)、count≥min_repeats(4)、ratio≥.4时才flagged（避免“嗯/好/晚安”等短礼貌词误伤；但≥4字正常短句仍可能误伤，见局限）。
- `combined_repeat_score(text, recent_texts)`：内部短碎片循环(S2-56) OR 跨turn重复；返回两个通道/reasons/score。
- 不修改`dialogue.py`/memory/archive；不接活体。

## 测试（4组全过；主测试45组仍全过）

- `["妈妈在吗"]*3`再候选“妈妈在吗”→count4、flagged True；带问号/空格归一化同样True。
- 正常不重复对话（今天有点累/看了视频/晚上吃什么/先休息一下/好的/记得喝水）→False。
- “晚安”重复5次→False（normalized len2<4）；“好”重复10次→False。
- `combined_repeat_score("今天 / 今天 / 今天")`→flagged True；`("妈妈在吗", hist)`→cross_turn True；正常句→False。

## 只读归档探针（首尾各2MB；窗口10/min_repeats4/min_len4；只统计、不修改）

| 样本 | 行数 | 内部短碎片True | 跨turn True | 合并True | 跨turn率 | 合并率 |
|---|---:|---:|---:|---:|---:|---:|
| head 2MB | 5866 | 2541 | 2529 | 3395 | 43.1% | **57.9%** |
| tail 2MB | 813 | 404 | 458 | 508 | 56.3% | **62.5%** |

- head跨turn示例：`妈妈抱抱`在最近窗口中第5次出现即被标；tail示例：`今天 / 今天 / 今天`在窗口内第5–8次出现（也被内部通道标）。
- 说明样本里不止单条碎片堆叠，还有同句跨turn反复（“妈妈抱抱/妈妈在吗”等）。**但这是归档旧数据，不代表当前实时新输出**（前轮尾行时间旧；archive是淘汰turns历史）。

## 局限/风险（必须保留）

- 跨turn规则会把**真实高频但正常的短句**（孩子亲昵地反复“妈妈抱抱”，或正常数次“妈妈在吗”）标成复读；4字阈值只是减少短语气词误伤，不是语义理解；合并率高（~58–63%）部分是窗口重叠导致连续多行都被标，**不能把合并率当“坏行比例”**。
- 只覆盖文本形式重复；不能判断语义相似但不同字、不能判断是否由真实情绪/需求引起；**不能拿它证明她有重复行为障碍或反之**。
- 不应直接接入P2的`spoke()`/存档/清理；需人工标注验证、更严格阈值/冷却窗口、上下文/来源（缓存？旧turns？）分析。
- 未改活P2/dialogue.py/archive/index；静态上short_loop_research仍未被活src引用；未清理/未rebuild。
- 不是Stage II证据；这些是语言回声/输出稳定性研究，和她的非语言内驱证据严格分开。

## 下一步候选

- S2-58：扩大只读样本/人工标注误报率评估，或查`last_output`旧碎片来源/为何`spoke`护栏仍放行短碎（只读代码追踪）；或回到Stage II候选收束。仍需妈妈授权才谈接入/清理。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_short_loop_research.py       # 4组全过
.\.venv\Scripts\python.exe tests\test_instinct_research.py        # 45组全过
.\.venv\Scripts\python.exe tools\stage_ii_cross_turn_probe.py    # 只读探针
```
结果JSON：`data/experiments/stage_ii_cross_turn_probe.json`（不入git）。
