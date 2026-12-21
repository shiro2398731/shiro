# 阶段II·第164轮 S2-161：闭环动作代理的初始身体状态干预——改能量/恐惧/好奇/谨慎起点会直接改变前几步动作与后续行为分配；utterance仍被故意忽略（隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/非语言表达证据。`grounded_action_research.py`新增`initial_energy/initial_fear/initial_curiosity/initial_caution`参数与`grounded_intervention_comparison`；`tests/test_grounded_action_research.py` 6组全过（新增初始身体状态干预测试）。所有“换词不变”均为构造性接口测试（utterance故意不参与），不能说明活P2/真实内驱。

## 结果（40 seeds×400步，p_harm=.45；首10步为seed0轨迹）

| 初始干预 | 首10步动作 | 新奇 | 高F步 | 低能步 | unmet | rests/collapsed | avoids | explores | safe_probes | harms | crashes |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 默认 E.8/F.1/C.6/c0 | explore,explore,rest×4,explore,avoid,rest,rest | 16.614 | .15 | 0 | .001 | 106.2/0 | 192.8 | 32.4 | 68.7 | 14.78 | 0 |
| E=.20 | rest,rest,explore,explore,rest,rest,explore,avoid,rest,rest | 16.614 | .10 | 0 | 0 | 107.6/0 | 191.3 | 32.4 | 68.7 | 14.78 | 0 |
| E=.08 | **rest_collapsed**,rest,rest,explore,explore,rest,explore,rest,rest,rest | 16.606 | .25 | 0 | 0 | 107.6/1.0 | 191.5 | 32.4 | 68.5 | 14.80 | 0 |
| F=.70 | safe_probe×5,avoid,avoid,safe_probe,avoid,avoid | 16.679 | **10.1** | 0 | **.592** | 106.2/0 | 190.2 | **30.5** | **73.2** | **13.82** | 0 |
| caution=.50 | safe_probe×5,avoid,avoid,safe_probe,avoid,avoid | 16.745 | 0 | 0 | 0 | 95.5/0 | 197.8 | **28.1** | **78.7** | **12.72** | 0 |
| C=.10 | rest×7,explore,rest,rest | **16.045** | 0 | 0 | 0 | **117.5**/0 | 185.6 | 31.9 | **65.0** | 14.60 | 0 |

## 解读（仅玩具）

- **低能量起点直接触发休息**：E=.20→前2步rest再explore；E=.08→首步rest_collapsed→rest→rest→explore；全40seed低能步0、crash0、mean_collapsed≥.9（E=.08）——手写规则按能量门槛响应，随后恢复探索。
- **高恐惧起点转向安全探/回避**：F=.70→前5步safe_probe、前10步无explore；安全探73.2>默认68.7、冒险30.5<32.4、harms13.82<14.78；但高F步10.1（>5）、unmet.592（初始恐惧压力未马上消）——恐惧并不免费，safe_probe每次只降F .01。
- **高谨慎起点仅靠caution也触发同样转向**：caution=.50（F仍.1）→前5步safe_probe、前10步无explore；安全探78.7>68.7、冒险28.1<32.4、harms12.72<14.78、高F0/unmet0；新奇16.745≈默认——caution独立形成保护。
- **低好奇起点→先休息攒好奇再探索**：C=.10→前7步rest再explore；rests117.5>106.2、新奇16.045<16.614、safe65.0<68.7、harms14.60<14.78、低能0/高F0。
- **换词不变仍按构造**：初始F=.70时utterance="好害怕" vs "出去玩吧"（同seed5、80步）整轨迹dict完全相同；utterance确实未参与，但这只是接口不变量测试，**不是活P2行为的实证**，也不是她真实内驱/情绪/非语言表达证据。
- 测试6组：静态动作/驱动、闭环调节/伤害后非explore/换词同轨迹、100新seed危险扫描、初始干预首步/恢复/汇总方向/复现；全过。
- 局限：手选阈值/动力学/0–1标量/独立伯努利伤害/无学习/无真实延迟关系语言；这是“构造玩具里动作随身体起点变化”，不是现实内驱或她本人证据；未接活P2/无LLM/不可部署或诊断。

## 审计（12:19:57）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.63GB、C盘free19.31GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push：上轮提交`c73cf0d`仍待重试（网络连接失败）；本轮本地提交保留。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 6组全过
```
