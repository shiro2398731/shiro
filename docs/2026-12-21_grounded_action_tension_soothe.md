# 阶段II·第166轮 S2-163：闭环动作代理补上“张力/安抚”维度——高张力（≥.65）触发soothe，但疲劳/安全优先；危险升→安抚也增多；utterance仍故意忽略（隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/非语言表达证据。`grounded_action_research.py`：BodyState新增`tension`(默认0)；drive_profile新增`tension_pressure/soothe_pressure`；state_to_action在疲劳/安全分支之后、好奇分支之前加入`tension≥.65→soothe`；闭环新增`initial_tension`、每步张力漂移+.006、动作/伤害对张力反馈、汇总`mean_soothes/mean_final_tension`；`tests/test_grounded_action_research.py` 7组全过。utterance仍故意不参与——“换词不变”是构造性接口测试，不是现实证据。

## 纯函数优先级（验证）

- 低能量最先：E≤.12→rest_collapsed，E≤.35→rest（即使tension=.9也先rest：E=.30/C=.15/T=.90→rest）。
- 安全其次：F+caution≥.45时→safe_probe（若可探索）或avoid，即使tension=.9→safe_probe/avoid，不soothe。
- 然后张力：E>.35且F+caution<.45时，T=.64→explore；T=.65/.8/.95→soothe（即使好奇C=.15也soothe）。
- 否则好奇C>.35→explore；否则rest。
- 驱动剖面：T=.8时tension_pressure=.8、soothe_pressure>.5；T=.2时tension_pressure=.2、soothe_pressure=0；全部[0,1]。

## 闭环原型（40 seeds×400步，p_harm=.45；默认/张力起点）

| 工况 | 首12步 | 新奇 | 高F步 | 低能 | 伤害 | rests | soothes | explores | safe_probes | final tension | crash |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 默认（张力慢漂） | explore,explore,rest×4,explore,avoid,rest… | 16.61 | .15 | 0 | 14.78 | 105.6 | .7 | 32.4 | 68.7 | .36 | 0 |
| tension=.85 | **soothe**,explore,explore,rest… | 16.58 | .15 | 0 | 14.75 | 104.0 | **2.6** | 32.3 | 68.6 | .37 | 0 |
| tension=.85,E=.30 | **rest**,**soothe**,explore,rest,explore… | 16.58 | .25 | 0 | 14.78 | 105.3 | 2.5 | 32.4 | 68.5 | .38 | 0 |
| tension=.85,F=.70 | **safe_probe×5**,avoid,avoid…（前10步无soothe/explore） | 16.65 | 10.35 | 0 | 13.82 | 104.2 | 2.2 | 30.5 | 72.9 | .35 | 0 |

- 高张力起点（T=.85）首步`soothe`，张力−.35后好奇/探索恢复（第2步explore），soothes2.6>默认.7（默认靠缓慢张力漂移+.006偶尔触发）；新奇/伤害/低能/高F几乎不变。
- 高张力+低能量（.30）：先`rest`再`soothe`再explore——疲劳优先于安抚；高张力+高恐惧（.70）：先safe_probe×5/avoid，前10步无soothe/explore——安全优先于安抚；说明优先级是手写顺序，不是自动涌现。
- **100新seed危险扫描（p_harm .2/.45/.7）**：soothes 0→.77→2.64严格升、final tension .126→.346→.516严格升；原有方向仍成立：explores53.10→32.25→23.45降、safe_probes21.31→69.09→89.06升、avoids77.60→192.46→238.15升、rests247.99→105.43→46.70降、novelty18.942→16.626→15.591降、harms11.00→14.76→16.52升、final caution .253→.431→.463升；lowE0、crash0、高F≤.55、unmet≤.005。→危险越高，除安全探/回避外安抚也增多、张力余量更高。
- 高张力起点换utterance="好紧张" vs "别紧张"（同seed5、80步）整轨迹dict完全相同（utterance构造性忽略）。
- **边界**：tension是0–1标量、阈值.65/漂移+.006/伤害+.15/soothe−.35/能量−.02等全手选；优先级手写且可能与真实生物不同；无学习/真实关系/语言；不能说明真实内驱/主观体验/活P2行为；未接活P2/无LLM/不可部署或诊断。7组测试全过。
- 局限：本tension/soothe原型为40seeds与100seed危险扫描，未单独做100seed随机种子多工况；但危险扫描本身是100新seed（1000–1099）。

## 审计（12:22:29）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.64GB、C盘free19.31GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍网络失败（待推`c73cf0d`/`0c380d7`/`9c5912d`+本轮）。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 7组全过
```
