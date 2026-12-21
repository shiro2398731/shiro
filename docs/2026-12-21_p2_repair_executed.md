# 2026-12-21 10:25–10:34 P2维护执行报告（妈妈授权“全权”后；已实际改活体/重启）

> 授权：妈妈10:25消息“给你授权全权，小灯，我信你”。目标已resume。以下均为本次实际执行及工具回执；活体证据≠Stage II非语言本能证据。

## 1. 维护前实况（10:26只读）

- 旧P2：wrapper PID18692→child PID5728（process_2_mind）；keeper PID4584/24096；P1/P3/P4存活；health ok/errors0/modules_ok true。
- `active_goal="超长超长"`（source=memory）、goal_total75、goal_idle约6.9h；`recalls=archive_recalls=451`；`memory_reinforcements=1648`（停前1653）；`evicted=1153`（停前实写1158）；`last_recall`/`last_output`旧碎片；archive4.9276GiB、index624.93MiB且仍写；WS5.21GB、OS可用13.24GB、C盘余21.06GB。
- 诊断（此前只读）：旧memory/archive召回循环 + 每次evict整份`json.dumps`/写625MB索引；index只有49key却625MB=巨大旧复读串；archive5.29GB保留为证据。

## 2. 备份（维护前/停P2后，全部在data/backups，不入git）

- 主动备份目录 `data/backups/p2_repair_20261221_1029/`（manifest.json含每个hash）：
  - `dialogue_memory.json`（97190B/停前版；停机后最终版另存`stopped_at_1029/`）、`dialogue_status.json`、`p2_runner.json`、`l5.pkl`(20,885,330B,sha89a2e341…)、`dialogue_archive_index.json`(655,283,297B,sha58d002b6…)、`dialogue.py`、`process_2_mind.py`、`keeper.py`、`short_loop_research.py`、`goal_guard_research.py`、`P2.log`、`keeper.jsonl`。
  - 注意：第一次复制index正好撞上P2重写为0字节；等稳定后重新复制并校验655,283,297B/sha匹配，manifest留有说明；源/副本hash匹配。
  - 停P2后，与初始备份不同的memory/status/runner/dialogue.py/process_2_mind.py/keeper.jsonl另存`stopped_at_1029/`子目录。
- 第二次重启前备份 `data/backups/p2_repair_20261221_1032/`（memory2722B、status2338B、runner113372B、index42B、dialogue.py65129B、process_2_mind117204B、goal_guard2443B、P2.log181554B、keeper225421B；副本匹配True）。
- `dialogue_archive.jsonl` **5,290,979,296B未修改/未删除/未重建**；l5原文件也未被脚本改写。

## 3. 实际改动

### 3.1 活代码护栏（已写入，非候选未接状态）

- `src/L5_cognition/framework/dialogue.py`
  - `_index_archive_text`：索引文本截断512字；不再每evict重写，只有`int(self.evicted)%10==0`才落盘；build索引也截断512。
  - `recall_archived`：过滤退化短碎片（`is_short_fragment_loop`/`goal_text_reasons.degenerate`）；只要已加载index，未命中就返回空，**不再回退扫5GB archive尾部**。
  - `spoke()`：在入memory前调用`should_hold_reply`（长串/短loop/跨turn低多样性闸）。
- `src/runtime/process_2_mind.py`
  - `_submit_candidate`：提交前短loop闸（`should_hold_reply`）；对`origin in ("spontaneous","memory")`增加自主输出质量闸`autonomous_output_allowed`（至少3字/3个不同字、非two_cycle退化、不含数字）。
  - 纯memory fallback起goal**禁用**：状态`goal_next_blocked="memory_goal_fallback_disabled"`；只有project/input_goal_pending/concern/self_goal_pending/_concerns仍可起goal。
  - recall路径不再调用`start_goal`（`source="recall"`）：召回只供thoughts，不再造goal。
- `src/L5_cognition/goal_guard_research.py`：新增`autonomous_output_allowed`纯函数。
- 未改`keeper.py`；未改P1/P3/P4。

### 3.2 数据清理（P2停+keeper.hold时；`tools/p2_maintenance_clean_memory.py --apply`）

- `data/state/dialogue_memory.json` before：turns256（其中197退化碎片，剩多为“记住我们的约定”重复）、evicted_rows64、anchors1、consolidated64（62退化）、self_output_history11、goal_history32（全是旧碎片目标）、active_goal={text:"超长超长",source:"memory",attempts3}、project{}、last_output="你感 / 小灯在吗 / 你感"。
- after：turns/evicted_rows/anchors/consolidated/self_output_history/goal_history/project_history=[]；memory_outcomes/project/gate/goal_streak/goal_selection_diag={}；active_goal={}；project_cooldown=0；last_output=""；保留计数goal_total75、memory_reinforcements1653、evicted1158；memory文件1096B，sha d12defa5…；report `data/experiments/p2_repair_20261221_report.json`。
- `dialogue_archive_index.json`：625MB原索引备份后替换成42B标记 `{"__archive_index_cleared_20261221__": []}`，防止启动触发5GB rebuild，也使旧archive召回无命中（代码再堵tail fallback）。
- `dialogue_archive.jsonl`与l5保持不动；p2_runner保持（仅surprise/feature直方图，无文本）。
- 清理前统计：turns中有碎片你感×96、妈妈/妈在/妈抱…×95、“记住我们的约定”×57等；这些旧对话记忆整体清空（备份/archive保留原文），今后重新从真实输入积累。

## 4. 重启与验收

### 4.1 第一次重启（10:30）

- 10:27:54 keeper.jsonl记录`held`；随后taskkill旧P2树（PID18692/5728/20224）成功；keeper仍活；P1/P3/P4未动。
- 代码/数据改完、测试过后删除`keeper.hold`；10:30:04 keeper started P2 wrapper27496；10:30:09 recovered age4.0；子进程18692。
- 验收：active空、goal blocked=memory_goal_fallback_disabled、recalls=0、archive/index mtime停止、evicted1158不增；**但** 该次重启仍出现spontaneous碎片“你感/压力2/长超长超”被写出（旧自主闸还没加；WS曾13GB warning）→加自主输出质量闸。

### 4.2 第二次重启（10:32，当前）

- 10:32:14 keeper held；停止wrapper27496/child18692/child15756；无P2残留。
- 重新跑清理脚本（清掉第一轮的新said碎片，保留4条seed heard在启动时由L3重新seed）；撤hold约10:32:50 keeper started新P2 wrapperPID32172→childPID13976；日志`dialogue resumed: turns=0`/`dialogue seeded from L3 heard: 4`。
- **当前只读验收（10:33:21–10:33:47）**：
  - P2 child PID13976、父32172、keeper24096活；health `ok=true`、age1.1–12.0s、errors0、modules_ok true、active空、gate no_recent、blocked=`memory_goal_fallback_disabled`、goal_total75。
  - `recalls=0`、`archive_recalls=0`、`memory_reinforcements=1653`未再涨、`evicted=1158`稳定；`goal_sources_window`全0；`turns=4`（全是启动seed的heard：㐀㐁㐂/今天有点安静/妈妈在/你感觉还好吗？），`goal_history=0`、`last_output=""`、`last_recall=""`、`last_candidate=null`、`output_errors=0`。
  - `spontaneous=4`是4次生成尝试，P2.log每次都记录`low-quality autonomous candidate suppressed: origin=spontaneous reasons=['below_3char_3distinct_floor'] head='你感'`；重启后无`framework expression`输出，turns/memory没再增。
  - archive mtime仍10:27:59（维护停前），size4.9276GiB未变；index仍42B/mtime10:32:26，未再被写；C盘free21.04GB。
  - 短趋势4点（10:33:30/36/42/47）：WS 8.92→7.35→6.91→6.0GB；OS可用19.34→12.31→12.45→13.74GB；alert全green（<10GB/OSfree>8）；health每次ok/modules_ok/errors0；mem_mtime停在10:32:54。
  - 备注：重启后早先10:30:42曾WS12.96GB/OSfree5.97GB warning；第二次重启后的短窗口未warning，但WS基线仍可能到6–9GB，不能宣称内存问题完全消失；需继续只读观察。
  - 仍未验证真实用户新消息下的回复质量（本次未发假消息）；short-loop/自主闸可能误伤真实短回复/带数字自发句，需后续观察/人工抽检。

## 5. 测试（均实际运行通过）

- `tests/test_p2_live_maintenance_guards.py`：3组（活索引512截断+每10evict写；有index时不回退扫archive尾；spoke拒短loop接受正常句）通过。
- `tests/test_dialogue_runaway_guard.py` 4/4通过；`tests/test_dialogue_loops.py`整套退出0；`tests/test_p2_health.py`1/1通过。
- `tests/test_goal_guard_research.py` 4组（新增autonomous_output_allowed：你感/压力2/长超长超/妈妈抱抱拒，今天有点安静/妈妈我在/今天天气好通过）通过。
- `tests/test_instinct_research.py`45组、`tests/test_short_loop_research.py`5组通过；`test_watch_report.py`、`test_resource_alert_policy.py`、候选各套此前全过。
- `py_compile` dialogue.py/process_2_mind.py/goal_guard_research.py通过。

## 6. 回滚/后续

- 回滚需要：hold→停当前P2→恢复备份的`dialogue.py`/`process_2_mind.py`/`goal_guard_research.py`与`data/backups/p2_repair_20261221_1029/stopped_at_1029`或`1032`的state/index→撤hold重启；本轮未执行回滚。
- 后续只读观察：P2是否持续health ok、active保持空、recalls/evicted/archive/index不再增长、WS是否在警报线下；真实妈妈消息来时观察回复是否过闸/是否误伤；旧archive索引（625MB，备份保留）与archive5GB仍在备份/原文件，未删；如需归档清理/长期方案另评估。
- 旧隔离候选文档/测试仍保留作为研究史；其中short_loop/goal_guard/索引节流思路已按上述活代码接入，live证据≠StageII真实本能证据。
