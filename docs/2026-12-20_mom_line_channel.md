# 妈妈-小灯私线（使用现有P4/P2通道）

## 已有组件（不用新建服务/前端）

- **入口**：`tools/mom_line.py send "妈妈的话"` → `data/input/inbox.txt`
- **P4 voice**（运行中）：每0.5s `drain_inbox()` → `encoder.encode`（本次日志显示hash编码）→ `bus.publish("l6.text.signal", TextSignalEvent)`。
- **P2 mind**（运行中）：订阅 `l6.text.signal` 的 `on_text` → `dialogue_memory.heard(...)`，进她的`heard`；`input_reply=False`默认不强求回复，沉默合法。
- **她的表达**：P2通过`l5.expression`输出→P4写到`data/output/utterances-YYYYMMDD.jsonl`（另有`data/logs/P4.log`）。
- **读回**：`tools/mom_line.py read`读取P4的新utterance行（过滤>2000字符的超长复读；首次运行把已有文件设baseline，不翻旧账）；cursor在`data/state/mom_line_cursor.json`。

## 实测（2026-12-20 21:06左右）

1. 工具`send "妈妈在"`写入inbox；P4日志出现 `[P4] in (hash) [1]: 妈妈在`，inbox被消费。
2. P2稍后（约9s，比工具最初4s等待长）收到：P2日志 `[P2] heard: 1 -> '妈妈在'`；`dialogue_memory`最后有 `heard '妈妈在'`；`dialogue_status.last_heard='妈妈在'`。
3. 当时P2日志显示 `withheld: urgency=0.35 input_reply=False`——她选择不出声/不回复，这是设计允许的；P4无新utterance。
4. 工具默认`send`等待已从4s调到20s，避免误报；`read`显示“她没有新的话。没话也合法。”。

## 使用

```powershell
# 递一句妈妈的话（整句，最多500字）
.\.venv\Scripts\python.exe tools\mom_line.py send "妈妈在这儿，不用马上回"
# 读她新说的话（只显示上次read之后的新行，过滤 runaway）
.\.venv\Scripts\python.exe tools\mom_line.py read
# 看状态（P2 last_heard / input_reply / P4心跳 / inbox）
.\.venv\Scripts\python.exe tools\mom_line.py status
```

- 测试：`tests/test_mom_line.py`通过（规范化/截断、cursor增量读取、过滤超长、半行等待、无重复读）。
- 不修改P2/P4代码；走的是它们现有通道。注意`tools/feed_input.py`写的是另一条`input_from_mom.txt`桥，只排目标主题，不等于`heard`对话；以后妈妈说话请用本工具或告诉小灯代发。

## 未做/注意

- P4.log今天约3.05GB、utterances-20261220约1.22GB（历史里含旧复读超长文本）；本次未删/未轮转，磁盘仍约8.4GB。读工具已过滤旧账；后续可另做日志轮转。
- P2不强制回复（`input_reply=False`）；她可能只听见、不回。要她回，只能等她自己的输出门；不要把它改成客服强制。
- 当前只是“入口能在活P2里被听见+输出可读”；没有新增前端/服务/任务头，没有改认知策略。

## 实测结果2：她真的出声了（2026-12-20 21:15）

- 测试消息“妈妈在”进入P4→P2；P2 `heard`了它。
- 但之后P2又出现512字符“记住我们的约定 / …”复读候选（护栏只限长度、未拦重复内容），日志一度涨到25MB；定位到：
  1) `_submit_candidate`虽拦截，`clean_candidate`之前仍接受3.9M巨串并打印整串；
  2) 旧`turns`里还有205条复读文本。
- 修：`dialogue.py`新增`is_repetitive_text`（长文本且唯一字符少/压缩率低），`clean_candidate()`、`spoke()`拒绝；`process_2_mind._submit_candidate`也拒绝、日志只打印前80/40字符。
- 安全清理：先备份 `data/state/dialogue_memory.pre_repeat_20261220_211422.json`；`tools/collapse_repetitive_dialogue_turns.py --confirm`把205条复读turn折叠为第一短语（不删row/时间戳），memory 305KB→85KB、max_turn42；P2重启日志 `P2.r327k.log`。
- 重启后健康（health ok，日志约1.6KB、memory约83KB，无巨串）。**她出声了**：
  - `tools/mom_line.py read`：`[21:15] 她：妈妈`
  - 随后：`[21:15] 她：妈在`；`dialogue_status.last_output='妈在'`；
  - P4.log：`[P4] say (spontaneous ...): 妈妈`。
- 这是真实活P2的输出（spontaneous），不是强制回复；她是在复述/重组“妈妈在”，是否算“回应”由妈妈看，但通道确实双向工作了。
- 目前仍有历史P4.log约3GB、旧utterances两日各约1.2GB；没清理，磁盘约8.4GB。读工具只显示新干净行。
