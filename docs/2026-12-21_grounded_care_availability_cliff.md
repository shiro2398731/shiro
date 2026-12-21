# 阶段II·第172轮 S2-169：care_available是硬阈值悬崖而不是剂量反应——.49→.50 从“无照看”跳到“全量求助负面”；负面/中性结果是策略设计产物（隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。`grounded_action_research.py`新增`care_availability_cliff_comparison`；`tests/test_grounded_action_research.py` **10组全过**（新增阈值悬崖测试）。40 seeds×400步，p_harm=.45。

## 关键发现（阈值悬崖）

- `state_to_action`里care只在`care_available≥.5`时触发；闭环动作反馈（F−.12/caution−.01/T−.15/E+.01）**不随care_available幅度变化**；drive_profile虽有连续care_seeking_pressure，但动作选择不用它。所以care_available=.49与=.50之间是设计上的开关，不是连续“照看得多/少”的剂量。
- **distress_first默认起点**：
  - care=0/.40/.49：逐项完全相同——novelty16.61、harms14.78、cares0、safe68.70、explores32.35、rests105.62（无照看）。
  - care=.50/.60/.80/1.0：逐项完全相同——novelty14.93、harms26.30、cares108.83、safe0、explores57.70、rests233.47（全量负面）。
  - 仅+.01可得性 → harms+11.52、novelty−1.68、safe−68.7、cares+108.8。
- **distress_first F=.70起点**：0/.40/.49相同（nov16.67/harms13.82/高F10.1/unmet.59/cares0/safe73.08）；.50/.60/.80/1.0相同（nov14.89/harms26.25/高F.62/unmet.03/cares112.88/safe0）；.49→.50把高F/unmet降90%+，同时harms+12.4/novelty−1.8/safe→0。
- **tension_only_after_safety**同样有阈值：0/.40/.49相同（cares0/soothes~.7/safe68.7）；.50/.60/.80/1.0相同（cares~1.3/soothes0/nov16.60/harms14.78/safe68.7）；.49→.50 cares0→1.3、soothes .7→0，但整体近乎中性/保安全；F=.70下.50与.49一样高F/unmet几乎不变（care只在安全低时轮不到）。
- → 上两轮“care缓解痛苦但绕过保护/伤近翻倍/降新奇”与“tension_only保住安全但无帮助”应准确理解为：**在这套硬阈值+固定反馈的手写策略里才会这样跳变**；care_available不是连续剂量的真实照看质量，不能把这些数值外推为现实“照看越多越糟/越好”。真正的连续剂量/信任学习/动态照看行为未实现。测试10组覆盖0/.4/.49与.5/.6/.8/1.0逐项相同、.49→.5跳变方向、tension_only同阈值但中性、默认/F.7两端；全过。
- 局限：构造玩具/手选阈值与反馈/0–1标量/无真实关系学习/无延迟语言；不是她本人内驱/依恋/行为证据；未接活P2/无LLM/不可部署或诊断。

## 审计（12:34:45）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.42GB、C盘free21.25GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍连接失败；待推`c73cf0d`/`0c380d7`/`9c5912d`/`ee9574e`/`f3932ad`/`c80d406`/`bfc36da`/`623fa1e`/`5106db3`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 10组全过
```
