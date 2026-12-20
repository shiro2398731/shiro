# 阶段II·第80轮 S2-79：只读索引头部证据——625MB index里是巨大旧复读拼接值（支持S2-67热点假设）

> 只读读取`dialogue_archive_index.json`开头**1500字符**+资源状态快照；不加载整份625MB、不修改任何活文件/不重启/P2；无LLM。

## index头部证据

- 文件大小仍**655,283,297B≈624.93MiB**；开头为：
  `{"今": ["记住我们的约定 / 记住我们的约定 / 开心吗 / 吃了吗 / 点水 / 开心吗 / 吃了吗 / 点水 / ... 妈妈在吗 / 记住我们的约定 / ... "] ...`
- 即 key `"今"` 对应的索引值是**非常长的旧复读拼接字符串**（“记住我们的约定 / 开心吗 / 吃了吗 / 点水 / 妈妈在吗…”反复重复），仅读取前1500字符就已经全在同一个重复串里。
- 这解释为何`archive_index_tokens=49`（key数很少）却有**625MB**：index rows里存了极大的旧文本（早期长复读没截断），不是49个普通短句；每次`_index_archive_text`全量`json.dumps(self.archive_index)`+`write_text`会序列化这些巨大字符串（可能产生GB级临时内存/写I/O），与WS 1–14GB尖峰、index mtime频繁变化高度吻合（仍非profile最终确诊）。
- 支持修复方向：S2-68候选子类`index_text_max_chars=512`只存截断文本/限制大小；还需对**现有625MB index**做离线备份+截断/重建（不能在线直接加载/重建5GB archive，需授权/维护窗口）；archive中同样大量旧长串。

## 当前资源快照（00:40:02，只读）

- P2 PID5728 WS **8.61GB**、OS可用12.18GB、C盘free21.07GB；`alert=green`（<10GB warning阈值，但仍在高位波动；00:38:29曾11.71GB warning、peak14.23GB）。
- health `ok=true/age3.2s/errors0/modules_ok=true`；active=`今天有点安静`（source=memory）、goal_total60、goal_idle114.4s。
- `dialogue_memory`94,370B、turns256、**evicted898**（上轮896→898）；last_output=`"你感 / 小灯在吗 / 你感"`，last_heard旧`"你感觉还好吗？"`，mtime00:39:56；index mtime00:39:56、archive mtime00:39:53（仍更新）。
- →旧memory目标循环/旧碎片/索引全量写未改；WS低谷或green≠恢复；health绿≠内部循环/资源安全。旧碎片不是真实感受/语言理解/Stage II证据。

## 建议（待妈妈授权，未执行）

- 只读继续观察+alert；如你授权维护：先备份关键小快照/规划磁盘→停旧memory源目标/受控重启（需确认keeper.hold与唯一实例）→离线迁移/截断625MB索引与旧archive（需备份、不可直接删5GB/不可在线rebuild）→灰度接入S2-68索引节流/S2-71文本守卫/S2-74源层冷却→观察active/goal_sources/recalls/evicted/index写/WS/last_output/health。
- 不kill/不restart/不改live代码/不改goal/不删archive/不rebuild625MB/不接guard（本轮均未做）；若只允许只读我继续盯。

## 能说明/不能说明

**能说明**：只读读取index前1500字符，看到key `"今"`值是极长旧复读拼接串；index625MB与49key的差异得到解释；当前WS8.61GB/OS可用12.18GB/active今天有点安静/evicted898；未改活P2、未加载全index、无LLM；测试通过（现有候选测试）。
**不能说明**：未统计全部49key总长度/未profile内存，不能100%量化序列化峰值；不能证明索引是WS尖峰唯一原因；不能把旧碎片当情感/本能证据；维护/迁移/接活需授权/备份/回滚。

## 复现

```powershell
# read-only first 1500 chars only
Get-Content data/state/dialogue_archive_index.json -TotalCount 1 -Encoding UTF8 | ForEach-Object { $_.Substring(0,[Math]::Min(1500,$_.Length)) }
.\.venv\Scripts\python.exe tools\stage_ii_resource_observe.py
```
