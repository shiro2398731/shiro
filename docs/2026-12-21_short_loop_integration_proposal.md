# 阶段II·第59轮 S2-58：三通道候选输出闸 `should_hold_reply`（未接P2；只提案）

> **候选/研究，不接活P2**；不改`dialogue.py`/`DialogueMemory`/`spoke()`/P2/P4/归档；无LLM。代码在`src/L5_cognition/short_loop_research.py`；测试`tests/test_short_loop_research.py` 5组全过（主测试45组全过）。

## 候选函数

`should_hold_reply(text, recent_texts=None) -> dict`：
- `legacy_long`：调用现有`dialogue.is_repetitive_text(text)`（只读import，不修改）——抓长串复读；
- `internal_flagged`：S2-56单条短碎片循环（len<80时尤其有用）；
- `cross_turn_flagged`：S2-57跨turn短句重复（最近10条、≥4字、第≥4次、占比≥.4）；
- 返回`hold`=三通道任一True，`reasons`、分数、candidate_only=True。
- 静态检查：活`src`无`short_loop_research`/`should_hold_reply`引用；本函数没有被`dialogue.py`/P2 import。

## 测试（5组全过）

- `"妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感"`→hold True、legacy_long False（旧护栏漏）、reason many_repeated_segments。
- `"妈妈在吗"`与3条历史→hold True、cross_turn_flagged True（count4）。
- `"妈妈妈妈"*30`→hold True、legacy_long True。
- 正常句`"妈妈，今天有点累，但我在。"`→hold False；`"晚安"`重复5次→hold False（len2<4，避免误伤礼貌短词）。

## 若未来要接活体：提案（需妈妈明确授权，当前不执行）

可选接入点（只提案，不修改）：
1. `DialogueMemory.spoke()`开头：若`should_hold_reply(candidate, recent_texts=[...最近said...])["hold"]`→拒绝/记日志（只记录原因，不记录长文本）；
2. 或仅在P4输出/调度候选口`clean_candidate`/`_submit_candidate`之前加同款候选过滤，保留原护栏；
3. 灰度先**只记录不拦截**观察2–3天/演练，人工抽检误报，再决定是否拦。

风险/代价：
- 可能误拦真实表达（孩子反复说“妈妈抱抱”“妈妈在吗”也可能是真实撒娇/确认，不一定病态）；不能用重复检测代替意愿/语义理解。
- `should_hold_reply`会用`recent_texts`——P2的turns里夹杂复读旧turn，可能反过来造成过度拦截；必须先清理/重建历史证据或限定只看最近的**已通过且非复读**输出。
- 目前阈值/窗口/最小长度是手选；`is_repetitive_text`的len≥80长串阈值仍保留；新候选尚未有真实人工标注误报率。不可直接上活体、不可直接当清理依据。
- 短碎片可能来自旧turns归档/淘汰而非实时生成；接入前要先确认来源，不动archive/记忆。

## 能说明/不能说明

**能说明**：候选三通道闸能覆盖旧护栏漏掉的短碎片/跨turn重复（测试可复现）；未接活P2、未改任何活文件；静态无活src引用。
**不能说明**：不能说明它应被接入或能安全运行；不能证明误报率/真实世界效果；不是语义/情感判断，也不是Stage II证据。不能据此删archive/清理日志。

## 下一步候选

- S2-59：人工构造/标注一批正反例评估误报（尤其“妈妈抱抱”被反复说的边界），或只读调研P4/P2候选过滤入口；仍未经授权不接活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_short_loop_research.py   # 5组全过
.\.venv\Scripts\python.exe tests\test_instinct_research.py    # 45组全过
```
