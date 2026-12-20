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
