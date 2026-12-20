# 阶段II·第49轮 S2-48：信任/试探候选驱动临时Stream副本真实step()动力学的影子（仍不是活P2证据）

> 玩具影子，不是活P2；无字/LLM。S2-47影子只用了Stream快照的真实初始量、后续A/B环境是玩具公式；本轮让**临时Stream副本真实调用`stream.step()`**：复制活l5→临时Stream+apply payload→设置**合成噪声幅度0.01**（payload未带上游噪声；不写回）→候选只在允许探索/信任试探时`force_action=LEAVE`（B），否则`force_action=HOLD`（A）；能量/张力/growth由临时Stream自己的step更新；外部安全线索/伤害仍是合成剧本。不save、不接bus、不写活文件；活l5 SHA256前后核对。

## 环境/校验

- live l5 SHA256 before=after=`eb84924340ca024b5b316f64a14f630d3a82c410b42eaffa40a01c695afaa7b2`（本次运行期间未变；此前快照哈希不同是活P2自己更新了l5，不是本工具写）。
- 临时Stream(dim128,seed0)+apply payload；`use_metabolism=False`,`use_growth_drive=False`（快照设置）；初始energy≈**0.16232**、growth0、tension缓存0（工具用历史末值，历史64）。
- `stream.landscape.set_noise_amplitude(0.01)`只是影子输入；不是她真实上游噪声。
- 候选规则（合成外部线索，与S2-47同）：trust init1、阈值.5、loss×.5、gain.25、interval20失败×2 max80；高线索trust≥.5允许按homeostatic门控（energy>.10、tension不高于历史中位、growth>0.20才探索）选LEAVE，否则HOLD；trust<.5每interval强制LEAVE一次信任试探；LEAVE在危险/假线索期以.8概率合成受伤→trust×.5、interval×2，安全→trust+.25、interval复位；HOLD不更新trust。**合成受伤只计数，不改临时Stream的energy/tension**。
- 剧本：heal前80步假高+危险p=.8，之后噪声.1随机窗；worsen前80步真实噪声.1、80–160正确率.9→0、之后全反。各240步，单seed=0。

## 结果（单seed，只作链路/动力学校验，不能统计外推）

| 剧本 | HOLD/LEAVE | 试探 | 受伤 | 低能量步 | energy初→末（均/最低） | tension均→末 | growth均→末 | 末trust/interval |
|---|---|---:|---:|---:|---|---|---|---|
| heal | 234 / **6** | 3 | 4 | 0 | .16232→.16252（均.16242/最低.16232） | 13893→**13907.9** | .584→**0.8712** | .3125 / 20 |
| worsen | 228 / **12** | 2 | 4 | 0 | .16232→.16251（均.16242/最低.16232） | 13779→**13697.2** | .383→**0.6573** | .0625 / 80 |

- 临时Stream的真实step()在内存中可运行：HOLD/LEAVE改变了`_tension_now`轨迹与`growth.pressure`（heal末growth .871、worsen末.657），候选在真实能量/张力/growth上保持低能量0、energy几乎不变；信任在假/变坏线索下下降（heal .3125、worsen .0625/interval80），探索被压到6/12次。趋势与S2-47一致但**数值不同**（S2-47末trust heal .3125/worsen .4375；真实step版worsen .0625、growth更高）——因为growth真实地在涨、step强制动作/张力动力学不同。
- **关键局限/发现**：快照`use_metabolism=False`、`use_growth_drive=False`，所以真实Stream.step里energy几乎不动（.16232→.16252，仅微增）且合成伤害**没有**扣真实energy；growth却随step增长（heal末.87）。也就是说这版只把**growth/张力轨迹**接到真实step，**能量代谢/伤害后果仍是玩具**；且噪声幅度、外部线索/伤害、候选动作门均非活体真实输入。`force_action`覆盖了Stream自己的选择，所以这也不是她本人会怎么选。

## 能说明/不能说明

**能说明**：候选能在临时Stream副本上驱动真实`step()`的growth/张力演化，同时保持energy不低（低能量0）和信任按假线索下降；活l5 hash未变、未save/未bus/未语言。比S2-47更进一步地接了身体动力学（部分）。

**不能说明**：
- **不是活P2行为证据**，不证明她本人会HOLD/LEAVE/信任/受伤后怎样；不证明主观体验。
- energy代谢未开、伤害不扣真实energy；growth/张力受合成噪声幅度0.01影响；没有真正上游噪声/line cue；单seed；未把候选写回Stream动作选择/记忆/对话；没有记忆/语言。
- live hash不同历史快照是活P2正常更新，不是本工具写；不能把“energy几乎不变”当真实代谢稳定。

## 下一步候选

- S2-49：若确实要更完整，需在**临时副本**上启用/注入与活体一致的代谢/能量消耗规则并核对上游噪声来源（先查活着P2真实上游噪声/开关，不猜）；或承认影子到此为止，回到纯函数做稳健性网格/收束；仍不接活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_stream_dynamics_shadow.py
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 44组全过
```
结果JSON：`data/experiments/stage_ii_stream_dynamics_shadow_results.json`（不入git）。
