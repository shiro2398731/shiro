# 阶段II·第169轮 S2-166：求助放回安全之后（care_mode="tension_only_after_safety"）——避免上轮的保护丢失/伤害翻倍，但高恐惧几乎没缓解、只剩很小张力安抚；仍纯玩具（不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋/非语言表达证据。`grounded_action_research.py`新增可选`care_mode`参数（`state_to_action`与`simulate_grounded_loop`；默认`distress_first`不变，S2-165旧测试/负结果保持）；`tests/test_grounded_action_research.py` **9组全过**（新增替代模式测试）；utterance仍故意忽略（构造性）。

## 两种care模式

- `distress_first`（默认，上轮）：E≤.35先rest；否则care≥.5且(fc≥.45或T≥.65)→seek_care；再安全/安抚/好奇分支。→高恐惧/高张力都被求助接走，绕过safe_probe。
- `tension_only_after_safety`（本轮新）：E≤.35先rest；否则**先安全**（fc≥.45→safe_probe/avoid，即使T高或care=.8也不求助）；安全低时若care≥.5且T≥.65→seek_care（替代自我安抚）；否则T≥.65→soothe；再好奇explore/rest。
- 静态：F=.7,T=.1,care=.8：distress_first→seek_care；tension_only_after_safety→safe_probe。F=.1,T=.8,care=.8：两者→seek_care。T=.8,care=0→soothe。F=.7,T=.8,care=.8：tension_only_after_safety→safe_probe（安全优先）。

## 闭环40seed（p_harm=.45）

| 工况/模式 | 首14步（seed0） | 新奇 | 高F步 | unmet | rests | soothes | cares | explores | safe_probes | avoids | harms | lowE/crash |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| F=.70,care=0 | safe_probe×5,avoid… | 16.67 | **10.1** | **.592** | 105.7 | .7 | 0 | 30.5 | **73.1** | 190.1 | **13.82** | 0/0 |
| F=.70,care=.8 distress_first（旧） | seek_care×3,explore… | 14.89 | .62 | .029 | 229.6 | 0 | 112.9 | 57.5 | **0** | 0 | **26.25** | 0/0 |
| **F=.70,care=.8 tension_only_after_safety** | **safe_probe×5,avoid,avoid,safe_probe…** | **16.66** | **10.1** | **.592** | 105.4 | 0 | **1.2** | 30.4 | **73.0** | 189.9 | **13.82** | 0/0 |
| 默认,care=0 | explore×2,rest×4,explore,avoid,… | 16.61 | .15 | .001 | 105.6 | .7 | 0 | 32.4 | 68.7 | 192.6 | 14.78 | 0/0 |
| 默认,care=.8 distress_first（旧） | …explore,seek_care,rest×5… | 14.93 | .15 | 0 | 233.5 | 0 | 108.8 | 57.7 | **0** | 0 | **26.30** | 0/0 |
| **默认,care=.8 tension_only_after_safety** | explore×2,rest×4,explore,avoid,rest… | **16.60** | .15 | .001 | 105.2 | 0 | **1.3** | 32.3 | **68.7** | 192.4 | **14.78** | 0/0 |
| T=.85,care=.8 tension_only_after_safety | **seek_care×2**,explore,explore,rest… | 16.55 | 0 | 0 | 103.8 | 0 | 5.5 | 32.7 | 67.5 | 190.4 | 14.95 | 0/0 |

## 解读（仅玩具）

- **避免了旧模式的灾难**：F=.70+care=.8时，新模式的safe_probes恢复到73.0（旧0）、avoid189.9（旧0）、harms13.82（旧26.25≈无照看）、novelty16.66（旧14.89≈无照看）、rests105.4（旧229.6）；不再把安全探/回避绕过，也没有伤害翻倍/新奇下降。
- **但高恐惧下几乎没有帮助**：新高F步10.1、unmet.592、novelty16.66与无照看（10.1/.592/16.67）几乎相同；cares仅1.2次/400步——因为一旦fc≥.45，先safe_probe/avoid，求助根本轮不到；照看只在安全低且张力≥.65时偶尔替代soothe。→它保住了保护，但恐惧缓解/安全基地收益也没了；不是成功。
- **默认care=.8**：新模式几乎中性——novelty16.60≈无照看16.61、harms14.78≈14.78、safe68.7、rests105.2、cares仅1.3、soothes0（替代了.7次soothe）；没有旧模式伤害↑/新奇↓，也没有可观的收益。
- **高张力起点T=.85**：首2步seek_care→explore、cares5.5、soothes0、novelty16.55≈无照看16.61、harms14.95≈14.78、高F/unmet0——仅轻微早期张力安抚；不是大改善。
- 换词（“好紧张” vs “不紧张”）整轨迹dict相同（utterance构造性忽略）；所有工况lowE0/crash0。**结论**：把求助限制到“安全低时替代自我安抚”能避免“求助绕过保护”的坏结果，但在这个玩具里care的作用被压到很小，恐惧高时无缓解；安全的依恋效应需要更丰富机制（信任/历史/照看者行为/安全替代等），不是一个care开关能解决。仅玩具/非她证据/未接活P2/无LLM/不可部署或诊断；9组测试全过。
- 局限：care_mode/阈值/反馈/优先级全手选；0–1固定care可得、无真实关系/学习/延迟/多威胁/语言；当前仅40seed，无100seed边界；不能说明真实依恋/安全基地/她本人内驱或行为。

## 审计（12:28:32）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.57GB、C盘free21.38GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍网络失败；待推：`c73cf0d`/`0c380d7`/`9c5912d`/`ee9574e`/`f3932ad`/`c80d406`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 9组全过
```
