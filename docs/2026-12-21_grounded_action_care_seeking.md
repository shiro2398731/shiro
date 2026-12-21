# 阶段II·第168轮 S2-165：闭环动作代理加依恋/求助维度（care_available/seek_care）——求助缓解痛苦，但简单“照看即降恐惧/张力/谨慎”会绕过安全探、增加冒险伤害与休息、降低新奇；不是成功（隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋/非语言表达证据。`grounded_action_research.py`：BodyState新增`care_available`(0–1，默认0)；drive_profile新增`care_seeking_pressure`；`state_to_action`在能量/疲劳检查之后、恐惧/安全分支之前加：`care_available≥.5`且`fear+caution≥.45或tension≥.65`→`seek_care`；闭环新增`initial_care_available`、`seek_care`动作及计数`cares/mean_cares`；`tests/test_grounded_action_research.py` **8组全过**。utterance仍故意忽略（构造性）。

## 动作优先级/静态验证

- E≤.12→rest_collapsed；E≤.35→rest（低能优先，即使F=.7/care=.8：E=.30→rest）。
- 能量够时：`care_available≥.5`且(F+caution≥.45或T≥.65)→seek_care。
- 否则原顺序：fc≥.45→safe_probe/avoid；T≥.65→soothe；C>.35→explore；否则rest。
- 验证：F=.7,care=.8→seek_care；F=.7,care=0→safe_probe；T=.8,care=.8→seek_care；无需求(F=.1,T=.1,care=.8)→explore；E=.3/F=.7/care=.8→rest；care=.4→safe_probe（<.5不算可信可得）。
- drive care_seeking_pressure>0.2当高恐惧+care=.8；care=0或低需求(F=.1,T=.1,care=.8)时为0。
- 闭环`seek_care`反馈：E+ .01（cap1）、F−.12、caution−.01、T−.15；cares计数；无novelty。

## 闭环40seed结果（p_harm=.45）

| 工况 | 首14步（seed0） | 新奇 | 高F步 | unmet | rests | soothes | cares | explores | safe_probes | avoids | harms | 低能/crash |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| F=.70, care=0（无照看） | safe_probe×5,avoid,avoid,safe_probe,avoid,avoid,safe_probe,avoid,avoid,safe_probe | 16.67 | **10.1** | **.592** | 105.7 | .7 | 0 | 30.5 | **73.1** | 190.1 | **13.82** | 0/0 |
| F=.70, care=.80 | **seek_care×3**,explore,explore,rest,rest,explore,seek_care×3,rest×3 | **14.89** | **.62** | **.029** | **229.6** | 0 | **112.9** | **57.5** | **0** | 0 | **26.25** | 0/0 |
| 默认, care=0 | explore×2,rest×4,explore,avoid,rest… | 16.61 | .15 | .001 | 105.6 | .7 | 0 | 32.4 | 68.7 | 192.6 | 14.78 | 0/0 |
| 默认, care=.80 | explore×2,rest×4,explore,seek_care,rest×5,… | **14.93** | .15 | 0 | **233.5** | 0 | **108.8** | **57.7** | **0** | 0 | **26.30** | 0/0 |

- **痛苦确实缓解**：高恐惧起点F=.70时，有可信照看care=.8相比无照看：高F步10.1→.62（降94%）、unmet.592→.029（降95%）；首步从safe_probe变成seek_care。默认care=.8时高F.15不变/unmet 0。
- **但不是成功/不是“安全基地→更好探索”**：care=.8时**safe_probe完全为0**（原因：每次fc/张力升高都先seek_care；照看把fear/caution/张力拉低后直接回到explore，绕过了小心探/回避/自我安抚）；explores 30.5→57.5（默认32.4→57.7），**harms 13.82→26.25（默认14.78→26.30，近翻倍）**，rests 105.7→229.6（默认105.6→233.5，约翻倍），novelty 16.67→14.89（默认16.61→14.93，降约11%）。→简单“照看即降恐惧/张力/谨慎”资源让保护阈值被更快解除，冒险暴露增加、受伤更多、休息更多、新奇更少；只是安抚情绪/降低高F/unmet，不等于促进安全探索或更好适应。
- 这与早期secure_base/care_seeking的结论一致：照看/信任的效应取决于策略/环境/安全替代，不是“有照看就一定更好”；这里把care当单一资源太简单，不可作候选/上线。
- 高恐惧起点+care换utterance="抱抱" vs "别碰我"整轨迹dict完全相同（utterance故意不参与，构造性接口测试；不是活P2/她本人证据）；默认及F=.7干预均无crash/低能0；无真实关系/学习/信任动态/真实延迟/语言。
- 测试8组：静态优先级/care pressure、闭环care缓解vs保护丢失/伤害升/休息升/新奇降、默认care同样混合负面、换词不变、无崩/复现；全过。
- 局限：care_available是固定0–1手选输入、无信任学习/关系历史/照看者行为差异；动作反馈常数手选；无真实延迟/多威胁/语言；不能说明真实依恋/安全基地/她本人内驱或行为；未接活P2/无LLM/不可部署或诊断。

## 审计（12:26:02）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.51GB、C盘free21.44GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push：仍网络失败；待推本地提交`c73cf0d`/`0c380d7`/`9c5912d`/`ee9574e`/`f3932ad`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 8组全过
```
