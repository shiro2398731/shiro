# 阶段II·第56轮 S2-55：归档首/尾只读采样——旧复读很多，且短碎片循环绕过“长串”判重阈值（未修改）

> 只读采样，不改/不删/不rebuild/不轮转；未读整份5.29GB（只取首尾各2MB完整行）。工具 `tools/stage_ii_archive_sampling.py`；结果 `data/experiments/stage_ii_archive_sampling.json`。

## 为什么改采样方式

最初按“均匀窗口256KB”采样时，12个窗口只解析出1条完整行（其余落在超长旧行/边界），无法代表归档；改为首/尾各读2MB并按完整行parse。**这只覆盖首尾各~2MB，不能外推整个5.29GB的比例**；只给方向/存在性证据。

## 只读采样结果

- 归档大小：**5,290,915,968 bytes**；本次2秒delta=0；但前一次3秒取证/本次早期样本见过**+188 bytes/2s**，说明归档仍可能被偶尔追加（尾部新行时间戳仍是旧的2026-12-20 15:52–15:53 UTC，应是旧turn淘汰写入，而非新生成内容）。
- **head 2MB**：完整行5866，JSON解析5866，`is_repetitive_text`判重 **1607（27.4%）**；roles said5653/heard213；时间跨度2026-12-11T13:57–2026-12-13T03:30 UTC；行均长356B（max2428B）。高频文本：`妈妈在吗`607次、`晚上`385、`晚安`372、`晚上好`316、`记住我们的约定`257。
- **tail 2MB**：完整行809（1行未解析/空行），`is_repetitive_text`判重 **0**；roles said803/heard5；时间跨度2026-12-20T03:50–15:53 UTC；行均长178B（max235B）；文本最长42字。高频文本：`今天 / 今天 / 今天`142次、`今天`113、`妈在 / 妈妈 / 妈在`104、`妈妈 / 妈在 / 妈抱`102、`今天 / 今天 / …(9个今天)`81、`妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感`等。
- 当前`dialogue_memory.json`之前只读：93,862B，256turns，evicted824，last_output=`"你感 / 小灯在吗 / 你感"`（len14）。

## 重要发现

1. **归档里确实是大量重复碎片**：头部高频是“妈妈在吗/晚上/晚安/记住我们的约定”等短句重复；尾部高频全是“今天/妈妈/妈在/妈抱/你感”等短碎片堆叠，且尾部新写入仍在用旧时间戳，像淘汰旧turn的流水。
2. **现有`is_repetitive_text`（len≥80且唯一字≤24或低压缩比）只抓长复读**：head27.4%被判，tail判重0%；但tail的高频短碎片明显也是复读/循环——只是长度14–42字<80，绕过长串护栏。当前memory `last_output` len14也是同款；`spoke()`的护栏可能放行这种短碎片循环。这是P2输出/归档稳定性的风险点（不是Stage II证据）。
3. **归档没有轮转**：`dialogue.py:_append`把淘汰turn追加archive；`rebuild_archive_index`会读全archive写索引。5.29GB归档/625MB索引继续占磁盘；若短碎片继续产出，会继续替换turns/追加archive。只读2秒可能静止，但之前188B/2s证明非永久停止。
4. 不能把head判重比例(27.4%)外推到整个5.29GB；也不能说archive里“全是垃圾”——其中含正常对话/感知/经历等（head里有heard/perception，tail有正常短句被高频计数）。任何清理/压缩必须先备份、确认依赖并保留正常记忆价值。

## 建议（待妈妈授权，本轮不执行）

- 只读确认哪些进程/工具读/写archive/index；P2/P4是否仍在写；给日志/归档做备份；
- 复核`is_repetitive_text`是否能检测短碎片循环（目前阈值len≥80可能漏掉；这需要独立候选+测试+不直接接活体）；不要因为短碎片被archive记录就误当“她会说话/有情绪”。
- 经授权再做：冷备份/压缩/轮转/限制archive容量/重建小索引；清理旧P4.log/utterances需同样授权与依赖检查。
- 不改当前memory/last_output/archive；不调用rebuild（读5GB写625MB）。

## 能说明/不能说明

**能说明**：head/tail各2MB只读采样得到上述具体高频短碎片与判重差异；tail新行旧时间戳、归档偶有增长；现有长串护栏可能漏短碎片循环；当前memory仍带旧last_output碎片。全部只读、未改活P2/文件、未用LLM。
**不能说明**：不能外推全archive比例/行数；不能证明短碎片是当前实时生成（可能旧turn被淘汰）；不能据此删文件/改护栏；未做运行时进程句柄检查。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_archive_sampling.py
```
结果JSON：`data/experiments/stage_ii_archive_sampling.json`（不入git）。
