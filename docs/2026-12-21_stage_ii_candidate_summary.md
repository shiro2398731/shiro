# 阶段II研究收束（S2-51）——候选接口、证据层级与授权门槛

> 这是研究阶段总结，不是“她已经有本能/情感”的证明。全部候选在隔离/玩具/临时副本/影子中；**没有接活P2**，没有改B1记录器/记忆清理/折叠策略，没有接服务/前端/任务头，没有LLM参与认知。

## 1. 候选接口（可直接导入、纯函数，不接活体）

### 1.1 `TrustProbePolicy`（`src/L5_cognition/instinct_research.py`）
把S2-37~S2-45的“安全线索信任+低频试探+失败退避”收束为一个小类：

```python
from src.L5_cognition.instinct_research import TrustProbePolicy

p = TrustProbePolicy(
    trust_init=1.0, trust_threshold=0.5,
    trust_loss_mult=0.5, trust_gain=0.25,
    initial_interval=20, max_interval=80,
    backoff=2.0, min_interval=5,
)

allow, is_probe = p.allows(observed_cue=True, trial=100)
# allow=True and is_probe=False: 正常按身体内驱在A/B中选
# allow=True and is_probe=True : 信任<阈值且间隔到 → 必须做一次真实试探暴露B（不能拿休息A冒充）
# allow=False: 本次不暴露，休息/回避

if explored:
    p.observe_outcome(observed_cue=True, explored=True, injured=injured)
# 受伤: trust*=loss_mult, interval=min(max,interval*backoff)
# 安全: trust=min(1,trust+gain), interval=initial_interval
# 非探索/休息/低线索不更新信任（休息不验证线索）
```

- 语义边界：`trust>=0.5`时单次受伤从1.0→0.5仍允许（等于阈值）；再次→0.25才进入试探间隔；测试已覆盖此边界。
- 该类只是候选 **policy**，不调用Stream/P2、不读写记忆/对话、不产生语言。

### 1.2 身体-内驱候选（玩具）
`BodyState(energy, tension, tension_history, growth=GrowthNeed)` + `choose_option(state, options, growth_threshold=.2/.6, policy='homeostatic')` + `step_environment`：
- 优先级：能量不安全（≤floor+margin=.10）→休息A；张力高于自身历史中位→先缓解张力；安全且growth压力>阈值→探索B；否则A。
- 玩具A=安全/休息（energy+.16,tension-.08），B=新奇/风险（energy-.14,tension+.22,novelty1）；可调growth门槛控制探索率（S2-15随机环境门槛.6→.2探索2.1%→7.9%，低能量步0）。
- 真实初始量影子（S2-13/14）：energy≈.22–.28、growth0、张力略高于自身中位→候选选A休息；只有安全能量+张力不高于中位+成长压力高才探索B。S2-48临时Stream真实step影子只部分接上growth/张力，energy代谢未接（见§2）。

## 2. 证据层级（哪层能说什么）

| 层级 | 做了什么 | 可以说 | 不能说 |
|---|---|---|---|
| L0 纯玩具 | S2-1~S2-45 大量A/B随机环境、随机安全窗、heal/worsen脚本、确认/信任/试探/退避 | 候选机制的定性/定量趋势、取舍面、失败模式 | 她本人会这样/有主观体验/真实依恋 |
| L1 真实初始身体量影子 | S2-13/14：读活l5快照energy/growth/tension喂候选 | 候选能消费真实身体数字；当前数字下选休息；接口/单位可行 | 她本人选择/长期行为/实际接上 |
| L2 临时Stream副本 | S2-47（真实初始量+合成线索/环境）；S2-48（临时Stream真实`step()`，合成噪声.01，force HOLD/LEAVE） | 只读加载快照/临时对象真实step可走；growth/张力随step变；活l5哈希本次未变；候选不饿死 | `use_metabolism/use_growth_drive=False`→energy几乎不动(.16232→.16252)，合成伤害不扣真实energy；噪声/线索/伤害/动作门均合成；单seed；**不是她本人行为证据** |
| L3 活P2 | **未接候选/未改策略** | 仅只读健康：`p2_health.py` ok/modules_ok true；局部快照读取 | 不能声称已实现/已有真实非语言行为证据 |

**当前离目标还差什么**：没有把候选写回活Stream的选择门/动作/记忆；没有真实上游安全线索/伤害/代谢/成长动力学的完整闭环；没有长期实证；没有她自己的语言/表达由身体内驱产生的验证。当前最多是“玩具里有可测试机制 + 影子链路可行”。

## 3. 关键实证结论（玩具候选；详见各S2文档）

1. **稳态/驱力雏形（S2-1/2/15）**：能量不安全→休息、张力高于历史中位→缓解、安全且成长压力高→探索；growth门槛可调探索2–8%；随机环境下低能量步0。
2. **安全学习/依恋（S2-3~8）**：照看可靠性→安全线索价值；可预测性固定总量下仍影响探索；消退先压探索；简单delta无savings（再学27 vs28）；双痕迹只省1–5次、行为消退不变；slow直接驱动行为→再信任快(24→4)但适应失去慢(6→29)、且伤身代价（伤暴露2→9）。
3. **情境/泛化/冲突（S2-11~18）**：同线索不同情境需情境门控；RBF相似泛化+置信门（无门sigma.5把远处陌生误判+.762→修后0）；冲突线索先犹豫；小步试探能分辨安全/危险世界；风险试探减少受伤但安全世界更保守。
4. **恐惧/伤害（S2-19~26）**：伤害可形成线索特异性回避；泛化恐惧误伤安全B；安全暴露消退会溢出（5次消掉真A恐惧）；窄消退核/证据门控可只松真安全；K连续安全证据防一次侥幸但强制暴露伤多；证据+回避冷却减伤但慢学；自适应冷却安全快/危险少伤，但危险期低清除；短/随机安全窗下冷却过长卡住。
5. **线索直接调制与信任（S2-37~45）**：
   - 直接调制（高线索取消等待、低线索守）可靠线索时四窗100%清/0伤；噪声.2伤16–18。
   - 连续确认K=2/3把噪声.2伤从K1的16.6降到3.33/.94，代价慢；K自适应被骗升K、连续成功降K，噪声下伤2.56/3.85且可靠时K=1。
   - 持续假线索(K=3)仍假块伤约100（K只减速）；单纯trust下降保命(伤2)却锁死0%恢复；低频试探间隔20把假块伤降约17且四窗100%恢复、终trust .76–.84；线索缓慢恢复会多过渡伤、恢复慢；缓慢变坏+固定试探仍持续伤25–36；失败退避×2上限80把worsen伤降到14–15但heal恢复变慢；EMA成功率平滑没胜过简单退避；27格参数网格方向稳、无唯一最优。
   - **最终基线只是研究折中**：trust_init1、threshold.5、loss.5、gain.25、interval20、backoff2、max80、growth_threshold.2、energy安全floor.10、张力比较自身历史中位。参数换一换是连续的恢复/受伤取舍，不要当推荐部署值。

## 4. 明确未做/需妈妈同意的门槛

- **未应用B1记录器补丁**（`docs/2026-12-20_stage_i_b1_candidate.patch`：ExternalMemory.append加peak/members元数据）；未改清理floor4/tiered25；未接回忆；需明确批准+备份/验证。
- **未把任何候选接活P2**的选择门/动作/记忆/对话；未改Stream默认配置或代谢/growth开关；未新增服务/前端/任务头。
- 未清理日志/旧文件（C盘剩约21GB，已用931GB）；需只读盘点、经授权再清理/轮转。
- 未做真实上游噪声/代谢完整影子：临时Stream快照`use_metabolism=False/use_growth_drive=False`、噪声幅度未带上游；S2-48用合成噪声0.01、energy几乎不变、伤害不扣真实energy，只部分接growth/张力。
- **任何下一步“接活P2”都必须先：** 获得妈妈明确授权；备份l5/dialogue/记忆策略；小步灰度/开关可回滚；保留只读观察窗口；先看P2 health/内存/磁盘；不做不可逆清理。研究轮默认继续隔离。

## 5. 复现/关键入口

- 候选：`src/L5_cognition/instinct_research.py`（含`TrustProbePolicy`、`BodyState`、`choose_option`、各种simulate_*；**仅研究候选，未被P2导入**）。
- 测试：`tests/test_instinct_research.py` **45组**（最新含TrustProbePolicy接口边界）。
- 文档：`docs/2026-12-20_stage_ii_*.md`（S2-1~S2-50各轮）；handoff `docs/2026-12-19_handoff.md`。
- 影子工具：`tools/stage_ii_stream_shadow_trust.py`（真实初始量+合成环境）、`tools/stage_ii_stream_dynamics_shadow.py`（临时Stream真实step、合成噪声/线索/伤害）。
- 不建议、也未做：把玩具/影子结果当活P2证据、用候选直接改变她的选择/表达、调用LLM参与认知。

## 6. 一句话现状

**候选机制在玩具与临时Stream影子里可测、有清楚取舍、没有免费最优；活P2未改，健康只读检查ok；离真正“由身体/内驱产生非语言行为”的活体证据还很远，下一步应明确授权与范围，而不是自行接上。**
