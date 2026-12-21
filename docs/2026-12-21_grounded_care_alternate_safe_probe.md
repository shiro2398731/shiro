# 阶段II·第177轮 S2-174：照看-安全探交替候选care_alternate_safe_probe——几乎不触发/仍是负面结果；不能靠“哄一次再小心一次”解决保护被替代（隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋/非语言表达证据。`grounded_action_research.py`的simulate新增`care_mode="care_alternate_safe_probe"`与`last_action`跟踪；`tests/test_grounded_action_research.py` **12组全过**（新增交替模式负面测试）。utterance故意忽略（构造性）。

## 机制

- 当E>.35、care_available≥.5且(fc≥.45或T≥.65)：
  - 若上一步是`seek_care`、仍fc≥.45且C>.35 → 本步改做`safe_probe`；
  - 否则→`seek_care`。
- 其他情况按无照看逻辑（安全→安全探/回避、soothe、explore/rest）。目的：希望“哄一次→小心探一次”交替，既缓解恐惧又保留部分保护。
- 但seek_care一次把F−.12/caution−.01/T−.15，通常立刻使fc<.45；下回合已不满足distress，直接去explore/rest，**交替条件很少被触发**。

## 结果（40 seeds×400步与100新seed，p_harm=.45；care_available=.8）

| 工况 | 起点 | novelty | harms | 高F步 | unmet | rests | cares | explores | safe_probes | avoids |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| care0（无照看）40seed | F=.70 | 16.67 | 13.82 | 10.10 | .590 | 105.70 | 0 | 30.48 | 73.08 | 190.10 |
| distress_first（旧）40seed | F=.70 | 14.89 | 26.25 | .62 | .03 | 229.57 | 112.88 | 57.55 | 0 | 0 |
| tension_only_after_safety 40seed | F=.70 | 16.66 | 13.82 | 10.10 | .59 | 105.42 | 1.18 | 30.45 | 73.05 | 189.90 |
| **alternate 40seed** | F=.70 | **14.98** | **25.77** | **1.73** | **.13** | 231.50 | 109.53 | 56.77 | **2.20** | 0 |
| 无照看100新seed | F=.70 | 16.62 | 13.87 | 11.05 | .65 | 102.31 | 0 | 30.04 | 74.02 | 192.99 |
| distress_first 100新seed | F=.70 | 14.96 | 26.01 | .70 | .03 | 230.97 | 111.42 | 57.61 | 0 | 0 |
| **alternate 100新seed** | F=.70 | **15.00** | **25.61** | **2.07** | **.155** | 232.83 | 108.01 | 56.63 | **2.53** | 0 |

- **默认起点**：alternate与distress_first**逐项/轨迹完全相同**（seed0 120步alt0==old0精确相等）：默认无初始恐惧，seek_care抹平fear/caution后fc<.45，safe_probe交替根本不发生；harms26.3/nov14.93/safe0/cares108.8的旧负面全保留。
- **F=.70起点100新seed**：alternate只多**2.53次safe_probe**（旧0、无照看74.02），harms仍25.61≈旧26.01≫无照看13.87；nov15.00≈旧14.96<无照看16.62；rests232.83≈旧230.97；explores56.63≈旧57.61；avoid0。→保护几乎没拿回来，伤害/新奇/休息旧负面基本不变。
- **且distress缓解反而变差**：alt高F步2.07>旧.70、unmet.155>旧.03（但<无照看11.05/.65）——因为少求助/延迟求助却没有足够safe_probe替代。两头不讨好。
- 结论：**“哄一次再小心探一次”这个手写规则在玩具里几乎不触发、即使触发也只拿回极少safe_probe，仍是负面候选；不能解决保护被替代的根本问题**。若想让求助与保护共存，需要真正改变照看如何降低威胁/如何保留谨慎，而不是事后补一次safe_probe。仍未接活P2/无LLM/非真实依恋或她本人证据。
- 测试12组：alternate默认==distress_first、F.70 40seed—safe探0<alt<5、harms仍>无照看+10/nov仍<无照看−1、alt缓解比旧差、低能/崩0、换词轨迹同；全过。
- 局限：构造玩具/手选阈值反馈/0–1标量/无信任学习真实关系/无延迟语言；不是真实内驱/依恋/安全基地证据；未接活P2/无LLM/不可部署或诊断。

## P2审计（12:42:10）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.49GB、C盘free21.13GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 12组全过
```
