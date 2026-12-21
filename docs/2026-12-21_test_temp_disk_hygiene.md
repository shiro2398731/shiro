# 阶段II·第205轮 S2-202：测试临时文件泄漏修复——`test_p2_live_maintenance_guards.py`不再遗留64MiB big.jsonl；清理49份确认测试产物回收3.14GiB（C盘free15.92→18.98GB）；备份/archive/活P2数据未动

> 工程维护/磁盘安全；无LLM、无活P2改动。**发现**：第205轮P2审计13:38:30磁盘free骤降至15.92GB（13:35为19.98GB）。只读排查：workspace `data/experience/ledger.jsonl` 400.6MB（活P2正常增长，不动）、`data/logs`3.57GiB（1227文件）、`data/experiments`46.8MiB、`data/backups`649MiB；`%TEMP%`发现49份`tmp*/big.jsonl`共**3,136MiB**，最早10:43:23、最新13:36:33。源码grep `big.jsonl`定位到`tests/test_p2_live_maintenance_guards.py:77`：该文件3处`tempfile.mkdtemp()`未清理，每次全套跑都留下64MiB+1B的big.jsonl（及小a.jsonl/bad.jsonl/big_index.json），于是磁盘逐步被测试垃圾吃掉。

## 修复

- `tests/test_p2_live_maintenance_guards.py`：新增`_mkdtemp()`（prefix `dsh_p2_guard_`，登记到`_TEMP_DIRS`）+`atexit`清理函数`shutil.rmtree(p, ignore_errors=True)`；3处`pathlib.Path(tempfile.mkdtemp())`改为`_mkdtemp()`。
- 清理：只删除`%TEMP%`下确认属于该测试的49个`big.jsonl`（条件：Name=`big.jsonl`、Length=67,108,865、父目录名`tmp*`）；其他临时文件、`data/backups`、archive、`data/experience/ledger.jsonl`均未动。
- 验证：删除后`big.jsonl`计数0；C盘free15.92→**18.98GB**（回收约3.06GB）；单跑`tests/test_p2_live_maintenance_guards.py`：4项全过（live index cap/batch、live recall no tail fallback、live spoke short-loop gate、live no archive full read），退出后新`big.jsonl`计数0，`%TEMP%`无`dsh_p2_guard_*`目录残留→atexit清理生效。全套53测试随后复核。
- 说明：这是测试卫生bug，不是活P2增长异常/不是备份问题；活P2的ledger增长属正常运行数据，保留。之后每次全套不再多留64MB临时垃圾。

## P2审计（13:38:30，修复前）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.53GB、C盘free15.92GB（修复后18.98GB）；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。备份审计最近ok/5份快照648.99MiB（未动）。
