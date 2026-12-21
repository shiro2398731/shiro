# 阶段II·第210轮 S2-208：慢恢复条件下的能量缩放follow-up——更慢回能并没有救活energy-scaled gain：rest_gain .12→.06→.03时照看的高F/unmet缓解整体缩小；.06自适应仍是“g1的缓解、g3的成本”（被g1支配）；.03极慢恢复时照看（g1/g3/adaptive）对高F/unmet几乎/完全没有缓解收益却继续多付harms/cares/rests；休息首段随恢复变慢延长2→4→7步（40seed草稿；隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。`grounded_action_research.py`新增`rest_energy_gain`参数（默认.12不变，旧行为不变）与`severe_slow_recovery_comparison`；`tests/test_grounded_action_research.py` **23组全过**（新增慢恢复负结果follow-up测试）。40 seeds×400步，p_harm=.45，初始E=.15、F=.70，rest_gain=.12/.06/.03，nocare/static g1/static g3/energy_scaled g3；全crash0、lowE0。utterance仍故意忽略（构造性）。

## 结果（40seeds均值）

| rest_gain | 策略 | novelty | harms | 高F步 | unmet | rests | cares | explores | safe_probes |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| .12 | nocare | 16.67 | 13.93 | 6.10 | .34 | 111.40 | 0 | 30.70 | 72.58 |
| .12 | static g1 | 16.40 | 15.85 | 4.00 | .23 | 128.53 | 16.02 | 34.48 | 62.52 |
| .12 | static g3 | 16.22 | 16.88 | 3.70 | .21 | 139.25 | 25.60 | 36.80 | 56.00 |
| .12 | energy_scaled g3 | 16.25 | 16.77 | 4.03 | .23 | 140.12 | 25.10 | — | 56.62 |
| .06 | nocare | 16.65 | 14.15 | 7.65 | .45 | 112.62 | 0 | — | 71.83 |
| .06 | static g1 | 16.38 | 16.07 | 6.20 | .39 | 129.72 | 16.02 | — | 61.17 |
| .06 | static g3 | 16.24 | 17.02 | 5.65 | .36 | 140.72 | 25.60 | — | 55.25 |
| .06 | **energy_scaled g3** | 16.25 | 17.00 | 6.20 | .39 | 140.20 | 25.15 | — | 55.80 |
| .03 | nocare | 16.62 | 14.65 | 5.70 | .73 | 136.45 | 0 | — | 69.47 |
| .03 | static g1 | 16.38 | 16.30 | 5.78 | .75 | 150.30 | 14.30 | — | 60.10 |
| .03 | static g3 | 16.27 | 17.18 | 5.85 | .77 | 158.80 | 23.25 | — | 54.75 |
| .03 | **energy_scaled g3** | 16.30 | 16.90 | 5.78 | .75 | 156.65 | 20.20 | — | 56.83 |

## 解读（仅玩具）

- **慢恢复没有救活energy缩放**：rest_gain=.06时，adaptive g3高F6.20/unmet.39=static g1（6.20/.39），但harms17.00≈g3 17.02、cares25.15≈g3 25.60、safe55.80≈g3 55.25——**仍是g1的缓解、g3的代价，被g1支配**（g1 harms16.07、cares16.02、高F6.20/unmet.39与adaptive相同）。rest_gain=.12时同样g1支配（adaptive高F4.03≈g1 4.00，harms16.77>15.85/cares25.10>16.02）。
- **恢复越慢，照看的缓解空间整体越小**：rest_gain .12→.06时static g1高F缓解（no-care基线上）4.00/6.10→6.20/7.65；g3高F3.70/6.10→5.65/7.65——连基线高F也因更多休息而改变（.12 6.10→.06 7.65：慢恢复让探索减少但也让部分回避/疼痛？具体手写动力学，仅记录现象）；noxious cost harms/cares仍维持。→**照看价值取决于恢复速度/基线痛苦；慢恢复时“少而低强度的照看”更合理或干脆不照看**。
- **极慢rest_gain=.03：照看没有缓解收益却仍付费**：nocare高F5.70/unmet.73/harms14.65/cares0；g1高F5.78↑、unmet.75↑、harms16.30↑、cares14.30、rests150.30↑；g3高F5.85↑、unmet.77↑、harms17.18↑、cares23.25；adaptive高F5.78↑、unmet.75↑、harms16.90↑、cares20.20。→在极慢恢复（持续低能）下照看不仅没帮到高F/unmet，反而增加harms/cares/rests（g1 harms14.30略低于nocare14.65但高F/unmet更差）；**再次说明severe/soft照看不是普适好，只在有足够恢复/能量余地且痛苦真实时才是折中**。
- **休息首段长度随恢复变慢延长**：soft g3 seed0 E=.15，rest_gain .12/.06/.03时初始连续rest为2/4/7步，之后才可能求助（E超过.35）——疲劳优先始终先休息，但持续疲劳会挤压任何求助/探索窗口。
- 结论（仅玩具）：energy-scaled gain原型在慢恢复下仍被g1支配，且持续疲劳/极慢恢复让照看无益甚至有害；**不推荐该自适应原型、默认行为未改，保留为负/限制结果**。手写阈值/概率/增益/反馈/0–1标量/固定p_harm、无真实内稳态/信任学习/关系；**不是真实依恋/照看剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。23组grounded测试全过。

## P2审计（13:49:08）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.15GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`460aab4`/`0af9254`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 23组全过
```
