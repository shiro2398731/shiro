# 阶段II·第225轮 S2-224：伤害后保护窗（post_harm_protect_steps=30）——“受伤刹车”独立于照看：F=.70无照看也把harms13.82→9.88、nov16.67→16.77、safe73→93，但高F9.8≈10.1不降、rests105.6→208.8/explores30.5→21.6；照看后保护窗（post-care30）补高F缓解（hard高F.15），两者组合both30最安全最低高F最高nov（hard harms9.35/高F.15/nov16.78/cares4.88/rests244.3/explores20.8/safe94.8；g3 harms9.43/高F.85/nov16.81/rests237.3）；F=.10时照看几乎无额外缓解（高F已0）、post-harm30已把harms10.4；仍非免费、仅40seed玩具

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。`grounded_action_research.py`新增`post_harm_protect_steps`参数（默认0，旧行为不变；可与post_care_protect_steps叠加）与`harm_guard_comparison`；`tests/test_grounded_action_research.py` **30组全过**（新增伤害后保护窗组合测试）。机制：每次伤害事件后设harm_protect_left=k；接下来k步内若状态→动作是explore则改safe_probe；与照看后的protect_left独立、OR触发；不阻断rest/avoid/soothe/seek_care等。40 seeds×400步，p_harm=.45，F=.10/.70，nocare/hard/g3 × none/postharm30/postcare30/both30；全crash0、lowE0。utterance故意忽略（构造性）。

## 结果F=.70（40seeds均值）

| 模式 | 保护窗 | novelty | harms | 高F步 | unmet | rests | cares | explores | safe_probes | avoids |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nocare | none | 16.67 | 13.82 | 10.10 | .59 | 105.62 | 0 | 30.48 | 73.08 | 190.10 |
| nocare | **postharm30** | **16.77** | **9.88** | 9.80 | .59 | 208.82 | 0 | 21.62 | 93.15 | 76.40 |
| hard | none | 16.19 | 17.60 | .95 | .07 | 145.53 | 32.50 | 38.83 | 51.02 | 132.12 |
| hard | **postharm30** | 16.73 | **9.95** | .68 | .06 | 238.55 | 6.40 | 21.85 | 92.25 | 40.95 |
| hard | **postcare30** | 16.64 | 10.90 | **.15** | **.01** | 225.97 | 13.10 | 24.15 | 86.40 | 50.38 |
| hard | **both30** | **16.78** | **9.35** | **.15** | **.01** | 244.30 | **4.88** | 20.80 | **94.78** | 35.25 |
| g3 | none | 16.21 | 16.93 | 1.62 | .12 | 136.07 | 26.82 | 37.00 | 55.40 | 144.70 |
| g3 | **postharm30** | 16.74 | **9.95** | 1.35 | .11 | 230.43 | 4.92 | 21.85 | 92.35 | 50.45 |
| g3 | **postcare30** | 16.66 | 11.15 | **.85** | **.06** | 205.30 | 11.75 | 24.80 | 85.08 | 73.08 |
| g3 | **both30** | **16.81** | **9.43** | **.85** | **.06** | 237.28 | **3.52** | 20.93 | 94.75 | 43.52 |

## 结果F=.10（无初始高恐惧，40seeds均值）

| 模式 | 保护窗 | novelty | harms | 高F步 | rests | cares | explores | safe_probes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| nocare | none | 16.61 | 14.78 | .15 | 105.62 | 0 | 32.35 | 68.70 |
| nocare | **postharm30** | **16.78** | **10.40** | 0 | 221.35 | 0 | 22.82 | 90.62 |
| hard | none | 16.13 | 18.30 | .15 | 146.32 | 32.02 | 40.25 | 47.55 |
| hard | **postharm30** | 16.74 | **10.38** | 0 | 242.95 | 4.90 | 22.75 | 90.40 |
| hard | **both30** | 16.75 | **10.35** | 0 | 243.32 | 4.78 | 22.68 | 90.70 |
| g3 | none | 16.23 | 17.55 | .15 | 136.57 | 25.88 | 38.58 | 52.00 |
| g3 | **postharm30** | 16.74 | **10.38** | 0 | 233.62 | 3.30 | 22.75 | 90.42 |
| g3 | **both30** | 16.74 | **10.35** | 0 | 233.82 | 3.25 | 22.70 | 90.58 |

## 解读（仅玩具）

- **伤害后保护窗是“受伤刹车”，可独立于照看**：F=.70 nocare+postharm30（完全不求助）harms13.82→**9.88**（−28%）、nov16.67→**16.77**、safe73.1→93.2、avoids190→76；但高F9.8≈10.1（几乎没变，因为它不降fear/tension，只把想explore改safe_probe），rests105.6→208.8（约翻倍）、explores30.5→21.6（−29%）。→即便不照顾，单靠“受伤后k步不冒险”就能把伤害压到比无照看低、新奇更高；但这是**减速/保护探**换的，不是缓解。
- **区分两种窗**：post-care30在照看后触发、直接承接fear降低后的“早返探索”，所以高F缓解最好（hard .95→.15、g3 1.62→.85）；post-harm30在每次受伤后触发、即使没照看也会刹车（nocare高F9.8≈10.1只是略降，主要是harms/safe/novelty变化）。两者互补：**post-care负责安慰后的节奏，post-harm负责受伤后的刹车**。
- **组合both30在F=.70最强（但最贵）**：hard harms9.35（<postharm30 9.95<postcare30 10.90<base17.6）、高F.15、nov16.78（>nocare16.67）、cares4.88（照看次数因伤少而大降，不是靠多照看）、rests244.3（nocare2.3倍）、explores20.8（nocare−32%）、safe94.8；g3 both harms9.43、高F.85、nov16.81、rests237.3、explores20.9、safe94.8、cares3.52。→同时获得最低harms/最高nov与强高F缓解，但休息最多、危险探索最少。
- **F=.10无恐惧可缓时照看几乎无额外缓解**：postharm30单独已把harms14.78/18.30/17.55→10.40/10.38/10.38、高F→0、nov16.74–16.78；both30与postharm30几乎相同（hard10.35 vs10.38、g310.35 vs10.38、rests仅+0.4/0.2、cares−0.12/−0.05），说明没有高F需求时**多加照看后窗几乎无益**，但**伤后刹车依然有效**——照看/保护窗分离：保护窗是伤害控制，照看是恐惧缓解，不能互相冒名。
- **非免费**：post-harm/both的代价=rests约翻倍、risky explores少约1/3、safe探升高、cares因更少伤害触发而减少；高F缓解仍取决于照看强度（hard both .15 vs g3 both .85 vs g1更低），保护窗不替代照看降fear；F=.70 g3 both仍残高F.85均值（更细尾部未测）。→严格照看/保护窗是工具箱：无照看可只装伤后刹车，有高F需求再加照看/照看后窗；没有单一免费最优。
- 局限：40seed草稿（未100seed边界/尾部验证）、手写阈值/概率/反馈/0–1标量、固定p_harm=.45、无真实信任学习/关系/内稳态；**不是真实依恋/照看剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。默认两个窗口k=0未变；30组grounded测试全过。

## P2审计（14:26:20）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.05GB、C盘free18.54GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`f882615`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 30组全过
```
