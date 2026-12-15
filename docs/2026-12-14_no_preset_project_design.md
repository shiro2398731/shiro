# 无预设项目系统设计

## 目标

项目主题只来自真实来源（妈妈输入、她的关切、当前项目延续），
不用外部词表、预设短语或旧记忆硬凑；没有合法来源时项目为空。

## 来源

`start_goal` 记录 `source`：

```text
input   妈妈的真实输入
concern 她的未解决关切
self    当前项目延续
memory  记忆池短语（不可建项目）
recall  内部召回（不可建项目）
```

启动优先级：`project(self) → input → concern → memory`。

## 项目门禁

`ensure_project_from_recent` 与 `settle_goal` 两处同时检查：

- 至少 3 次 `input/concern/self` 同主题尝试；
- 主题 2–18 字、非问句、非自述（`clean_project_theme`）；
- 不在 `preset_themes`；
- 不是上一项目主题；
- 无 active project、无 cooldown。

拒绝写 `project_gate`：

```json
{"reason":"no_allowed_source","blocked":{"source":20}}
```

## 预设词

持久化黑名单：`喝点水`、`妈妈抱抱`、`早点睡`、`晚上好`、`晚安呀`。
用于目标候选、项目主题、输出候选（`scrub_presets` 与 `_submit_candidate`）。

## 输入桥

```bash
python tools/feed_input.py "主题"
```

写入 `data/state/input_from_mom.txt`；P2 主循环读取并消费，进入
`input_goal_pending`，以 `source=input` 启动目标。只排队一个目标。

## 项目生命周期

- 阶段：每个关联目标写 `{text, success, reward, t}`，最多 12 条；
- 完成：3 次成功，或 2 个目标且净进度 ≥ 0.002；
- 放弃：3 次失败；
- cooldown：完成后 2 个目标；
- 自传：started / completed / abandoned，按 `(event,text,created)` 去重。

## 当前状态

```text
build = r301
project = {}
gate = no_allowed_source
项目历史 16：完成 10 / 放弃 6 / 62.5%
真实 input 项目：好好睡觉（3 阶段，abandoned）
```

## 边界

不证明主观体验；项目主题是短生活短语；没有来源就空着。
