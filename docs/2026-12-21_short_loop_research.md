# 阶段II·第57轮 S2-56：短碎片循环检测候选（只研究模块+测试，不接活P2）

> **候选研究，未接活P2**；不改`dialogue.py`/`DialogueMemory`/`spoke()`/归档/记忆；无LLM。模块 `src/L5_cognition/short_loop_research.py`、测试 `tests/test_short_loop_research.py`、只读探针 `tools/stage_ii_short_loop_probe.py`。

## 动机（来自S2-55只读归档采样）

现有`dialogue.is_repetitive_text(text)`只在**len≥80**时判断唯一字符≤24或zlib压缩比<.30，抓长串复读；但归档尾部大量短碎片循环（14–42字）漏网，如：
- `"你感 / 小灯在吗 / 你感"`（3段，你感×2）
- `"妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`（7段共5段重复）
- `"今天 / 今天 / 今天"`（9连“今天”）
当前memory `last_output` 也是len14同款；旧护栏对tail 2MB样本判重0%。

## 候选函数

`short_loop_research.short_fragment_loop_score(text)`：
- 用`/ ／ | 换行 、 , ， ; ；`切段（strip空段）；
- n_segments≥3 时：
  - `top_count≥2` 且 `top_ratio≥.6` → `dominant_repeated_segment`；
  - `repeated_segment_ratio≥.6` 且 `top_count≥2` 且 `unique_ratio≤.65` → `many_repeated_segments`；
- 无分隔符：长度≥6且是1–4字单元重复≥3次（排除哈/呵/嘿/嘻/哇/啊/哦/嗯等笑声/语气单元）→`compact_unit_repetition`；
- 返回flagged/score/reasons/分段统计；`is_short_fragment_loop(text)` bool。
- **不会**编辑活代码；只提供可测试启发式候选，不声称是最终/无误检测器。

## 测试（`tests/test_short_loop_research.py` 3组全过；`tests/test_instinct_research.py` 45组仍全过）

正例（均True且旧护栏因len<80漏掉）：`"你感 / 小灯在吗 / 你感"`、`"妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`、`"今天 / 今天 / 今天"`、9×今天、`"妈在 / 妈妈 / 妈在"`。
负例（均False）：`"妈妈，今天有点累，但我在。"`、`"我今天看了视频，学到一个知识点。"`、`"妈妈在吗？"`、`"你感觉还好吗？"`、`"晚上 / 明天"`、`"哈哈哈哈哈"`、`"嗯嗯嗯"`、`"今天 / 明天 / 后天"`、`"妈妈 / 爸爸"`。
- 边界：7段例（top_ratio.429）初版漏掉，已加入 repeated_segment_ratio≥.6 + top_count≥2 + unique_ratio≤.65 规则捕获；正常句仍False。
- 长复读`"妈妈妈妈"*30`旧护栏True、新候选也True（两者不冲突）。

## 只读归档探针（首尾2MB样本；非全5.29GB比例）

| 样本 | 行数 | 旧护栏True | 新候选True | 新增抓(新True旧False) | 旧True新False |
|---|---:|---:|---:|---:|---:|
| head 2MB | 5866 | 1607（27.4%） | **2541（43.3%）** | **934** | 0 |
| tail 2MB | 811 | **0（0%）** | **402（49.6%）** | **402** | 0 |

- 新候选在tail抓到约一半样本行（`今天 / 今天 / 今天`等）；示例分数1.0、原因dominant_repeated_segment/many_repeated_segments，旧护栏全漏。
- head中新增934行，多为`"妈在 / 妈妈 / 妈在"`、`"今天累吗 / 今天 / 今天累吗"`等；旧护栏原本只抓长重复。
- **不能外推全5.29GB比例**；只读样本，未改归档/索引/当前memory，未调用rebuild/delete。

## 局限/风险

- 启发式可能误判正常重复表达（如抒情“妈妈 / 妈妈”、歌词“啦啦啦”等；笑声/语气单元已排除一些，但不是万全）；需人工审阅/灰度阈值，**不能直接接活P2**。
- 只按单个文本内部检测；无法抓“妈妈在吗”这类正常短句**跨turn反复出现607次**（需要跨turn重复率/时间窗检测）；也不能抓“妈妈/妈在/妈抱”3段全不重复的碎句。不能声称完全解决复读。
- 不是Stage II证据；不证明她“会说话/有情绪”，反而提醒语言回声需与真实非语言行为分开。短碎片若持续出现，需查来源（旧turns淘汰 vs 新生成）。
- 未改`dialogue.py`/P2；未授权不接活体/不清理archive。静态上该新模块还未被活src引用（本轮仅测试/工具导入）。

## 下一步候选

- S2-57：扩大只读样本/统计新候选的误报（读更长样本或语料人工样本），或研究跨turn短句复读率候选；仍不接活P2，需妈妈授权才谈接入/清理。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_short_loop_research.py       # 3组全过
.\.venv\Scripts\python.exe tests\test_instinct_research.py        # 45组全过
.\.venv\Scripts\python.exe tools\stage_ii_short_loop_probe.py    # 只读样本
```
结果JSON：`data/experiments/stage_ii_short_loop_probe.json`（不入git）。
