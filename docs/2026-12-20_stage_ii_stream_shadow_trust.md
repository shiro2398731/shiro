# 阶段II·第48轮 S2-47：信任/试探/退避接临时Stream副本——真实初始身体的只读影子（不是活P2证据）

> 玩具影子，不是活P2；无字/LLM。前46轮都是纯函数玩具；本轮把“信任+低频试探+退避”接进**临时Stream副本**：复制活`data/state/l5.pkl`到临时目录→pickle读入payload→`Stream(dim=128,seed=0)`+`persist.apply_l5_payload`；只读取真实`energy`、`growth.pressure`、`_tension_now`/`_tension_history`，不调用save_l5、不接bus、不写活文件；活l5 SHA256前后核对。候选在内存里用真实初始量跑**合成安全线索/玩具A-B环境**（240步，单seed），明确不是她的真实行为证据。

## 真实快照与只读校验

- live `l5.pkl` SHA256 before = after = `aa9dface71411c79e54c9c92635ecc365d418d88e511a2f22a996a6036673f61`（未改）。
- 临时Stream载入成功；真实初始：
  - energy ≈ **0.24405**
  - growth.pressure = **0.0**
  - tension_now = **13910.876**；最近64张力中位 = **13904.305**；归一化当前张力≈**1.00047**
- 注：apply payload后`_tension_now`为0（可能是缓存字段），工具用历史末值兜底；`growth`用`pressure`。不保存/不回写。

## 影子候选（纯函数 `instinct_research.shadow_trust_body_rollout`）

- 初始BodyState用上述真实energy/growth/张力历史（按中位归一化）；选项A=安全/休息（energy+0.16,tension-0.08），B=新奇/风险（energy-0.14,tension+0.22）；growth_threshold=.2。
- 外部独立线索/信任逻辑：trust init1；高线索且trust≥.5→允许按homeostatic在A/B间选；trust<.5每interval20允许一次**信任试探**（强制B测试线索，不能用休息冒充安全）；B高线索安全→trust+.25、interval重置20；B高线索受伤→trust×.5、interval×2（max80）；A休息不更新trust。
- 剧本（**合成**，仅内存）：
  - `heal`：前80步线索强制高+环境危险p=1；之后线索噪声.1+随机安全窗20/危险块30，共240步。
  - `worsen`：前80步线索真实噪声.1；80–160步线索正确率.9→0；160–240步完全反着亮；随机安全窗/危险块，共240步。
- 影子结果（单seed=0，只作链路校验，不可当统计/她本人）：

| 剧本 | rest/探索B | 试探次数 | 受伤 | 低能量步 | 均能量/最低能量 | 末growth | 末trust/interval |
|---|---|---:|---:|---:|---:|---:|---:|
| heal | 235 / **5** | 3 | 4 | 0 | .986 / .404 | .450 | .3125 / 20 |
| worsen | 230 / **10** | 2 | 3 | 0 | .984 / .404 | .367 | .4375 / 20 |

- 在真实初始量与合成环境里，候选没有饿死（低能量0、最低 energy.404、均.984–.986），但被假块/变坏线索伤到几次后信任降到.31–.44，之后更保守（探索只有5–10/240）；仍会按间隔试探，没有永久关门，也没有无限受伤。与上一轮单seed纯函数趋势一致，但这不是新的统计结论。
- 工具同时抓到了自己的bug并修复：影子helper最初把“试探时选择休息A”当作安全成功加信任；已改为试探必须强制B暴露，A休息不更新trust（修正后worsen最终trust从1.0→.4375、受伤14→3）。

## 能说明/不能说明

**能说明**：候选链路能只读载入临时Stream真实快照、用真实初始body量驱动；影子运行完成、活l5哈希未变（未改活P2）、无save/无bus/无语言；并暴露修正了一个信任更新bug。只证明集成/影子流程可行。

**不能说明**：
- 绝不是活P2行为证据，不证明她本人会信任/试探/受伤后谨慎；不证明她会“心疼妈妈”等主观。
- 真实初始只读取一次快照；影子里的安全线索、环境、伤害、选项收益全是合成玩具；只有单seed；未把候选写回Stream/动作门/记忆/对话；没有经过真实身体metabolism/张力动力学或真实线索。
- `apply_l5_payload`/临时Stream对象加载是否与main完全同构仍需更严校验；本次只核对l5文件哈希未变，未核对进程/内存活体。

## 下一步候选

- S2-48：把影子环境的A/B真实接到Stream副本的energy/tension/growth动力学（允许临时副本step/内存更新，绝不save），做更贴近身体的影子；或先在纯函数里扫信任/探针小网格稳健性；仍不接活P2。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_instinct_research.py   # 44组全过（含shadow trust body rollout invariants）
.\.venv\Scripts\python.exe tools\stage_ii_stream_shadow_trust.py
```
结果JSON：`data/experiments/stage_ii_stream_shadow_trust_results.json`（不入git）；纯函数 `shadow_trust_body_rollout` 在 `src/L5_cognition/instinct_research.py`。
