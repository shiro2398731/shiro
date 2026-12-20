# 阶段II·第68轮 S2-67：只读定位内存/索引尖峰热点——每次eviction都整份重写625MB archive_index（未修改）

> 只读代码与状态证据；**未改`dialogue.py`/P2/任何活文件**；无LLM。发现一个高度可疑的写入放大热点；原因尚未通过profile/日志证实，但代码路径明确，需妈妈授权才可修。

## 热点代码（`src/L5_cognition/framework/dialogue.py`）

- `_append(row)`（约line997起）：当`turns`达到`capacity`（当前256）时淘汰最低salience旧turn；若配置`archive_path`，在`not respect_suite_lock or not suite.lock`时：
  - 把旧turn `json.dumps(old)`追加到`dialogue_archive.jsonl`；
  - **紧接着调用 `self._index_archive_text(str(old.get("text", "")))`**。
- `_index_archive_text(text)`（line250–262）：
  ```python
  for token in set(tokens(text)):
      rows = self.archive_index.setdefault(token, [])
      if text not in rows:
          rows.append(text)
          if len(rows) > 8:
              del rows[:-8]
  if self.archive_index_path:
      p = Path(self.archive_index_path)
      p.write_text(json.dumps(self.archive_index, ensure_ascii=False), encoding="utf-8")
  ```
  → **每次调用都整份序列化并覆盖写整个`archive_index`**（当前文件655,283,297B≈625MB）；不是增量写、不节流、不批量、不设大小上限。
- `rebuild_archive_index()`（line1414起）也会`path.read_text()`读整份archive重建并写回（5GB/625MB），更不能随意调用。

## 只读观测与此路径吻合（强相关，未最终因果确诊）

- 当前`data/state/dialogue_archive_index.json`大小约**624.93MiB**，近期mtime频繁变化：00:24:10→00:24:29→00:25:43→00:26:01→00:28:16…；archive.jsonl也同周期偶写。
- 当前`evicted`持续增长：**824→840→842→845→848→849→853→854→856→858→861**（几分钟内+37）；每次evict都会触发上述`_index_archive_text`→整份625MB重写路径（如果`archive_index`非空/路径配置）。
- P2 PID5728 WS在约1–14GB间快速锯齿：00:24:27 1.37→00:25:54 14.23GB→5秒后00:25:59 0.84GB→00:26:05 4.73→00:27:32 6.11→00:28:21 6.76GB；OS可用内存随之6.31–20.4GB波动。
- 同时`dialogue_status.json`：`active_goal_text="记住我们的约定"`、`source="memory"`、`recalls=209`、`archive_recalls=209`、`memory_spontaneous=241`、`memory_reinforcements=1243`、`last_recall="妈在 / 妈妈 / 妈在 / 妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在"`、`last_candidate=None/last_source=withheld/last_ready=False`、`semantic_available=False`；turns256、evicted856。→ 旧memory/archive召回循环导致输出旧碎片/淘汰旧turns持续发生；每次淘汰可能触发625MB索引整份重写。
- `archive_index_tokens=49`（status）但文件625MB：可能索引只有49个key但每个key存了8条很长旧文本（早期长串复读）；本次未加载625MB index去验证（避免IO/内存），只是合理怀疑并提示。
- 健康检查ok/errors0/modules_ok true仅表示心跳/模块/错误统计正常；不反映这种高内存/IO热点。

## 可能机制（待验证）

旧memory召回循环→每几秒新增turn/淘汰旧turn（evicted增长）→`_append`调用`_index_archive_text`→对625MB（含巨大旧文本值）`archive_index`做`json.dumps`+`write_text`全量序列化/写入→临时大字符串/内存复制造成8–14GB尖峰、OS可用内存骤降，写完后释放→WS跌到<1GB；同时archive增长、磁盘写入大。**这能解释周期性锯齿、index mtime频繁、evicted增长；但未做内存profile/日志验证，不排除其它对象/GC因素。**

## 提议修复方向（仅提案，未改代码；需授权/评审/备份/回滚）

1. **停止每次evict同步全量写索引**：`_index_archive_text`只更新内存+dirty标记；由后台节流/flush（如每N evict或每T秒/退出时）落盘，避免每turn写625MB。需保证崩溃后索引可从archive重建、但rebuild本身也要先解决大archive问题。
2. **限制index里每行/每key大小**：index rows存text截断（例如≤512字符/cap8）而非整段旧长复读；总key数/总字节上限；超限淘汰/不索引；旧625MB索引先备份再迁移（避免直接加载/写入）。
3. **限制/轮转archive**：archive.jsonl当前4.93GiB，不应无限evict追加；设容量/冷归档/压缩（先备份、依赖确认、授权）。
4. **打断旧memory循环**：active goal从旧memory“记住我们的约定”来源，recalls/archive_recalls209、last_recall旧碎片；需查goal selection/记忆召回机制，防止旧碎片反复reinforce/主动goal（需代码评审+授权；不能只靠短loop输出护栏）。
5. **先备份与灰度**：先备份关键state（已做小快照`data/experiments/p2_watch_backup_20261221_002831/`，但不含l5最新? l5 snapshot已含；archive/index未复制），再在维护窗口评估受控重启/修复；不要无备份直接kill/删5GB/rebuild625MB。
6. **测试**：未来改代码需加测试验证index写入频次/string长度上限/崩溃恢复/无数据丢失；当前只写提案与只读证据。

## 能说明/不能说明

**能说明**：`dialogue.py`代码路径明确每次evict调用`_index_archive_text`，后者每次整份`json.dumps(self.archive_index)`+`write_text`到625MB索引文件；近期evicted持续增长、index mtime频繁更新、WS1–14GB锯齿、OS可用内存低至6.31GB、active旧memory/旧碎片循环；高度相关疑为该写入放大+旧memory循环导致（非最终确认）。未改任何活文件/未kill/未rebuild/未清理/无LLM；测试45+5组全过。
**不能说明**：未profile内存/未读625MB索引内容/未读新P2日志堆栈，不能100%确诊；不能证明修复后一定解决/可直接上live；不能把旧碎片当情感/StageII证据；任何修复/维护/清理需妈妈明确授权与备份/回滚。

## 复现/证据

```powershell
# read-only code path
Select-String -Path src\L5_cognition\framework\dialogue.py -Pattern '_index_archive_text|write_text\(json.dumps' -Context 2,2
# live read-only
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
.\.venv\Scripts\python.exe tools\stage_ii_p2_trend.py
```
