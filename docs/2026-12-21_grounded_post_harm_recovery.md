# 阶段II·第217轮 S2-215：伤害后非语言恢复轨迹——所有模式受伤后下一步从不explore、前5步无人explore（短期回避/保护普遍）；下一步nocare 99.5% avoid，hard 75.3% seek_care/24% avoid，g1 37.2% seek_care/62.8% avoid，g3 72.4% seek_care/27.5% avoid；重新explore的平均等待nocare20.19>g1 17.00>g3 15.35>hard14.40步；10步内恢复explore比例9.7%<16.1%<25.7%<37.7%——照看求助更快降fear、缩短回避/保护期→更早重新冒险→解释harms升（40seed草稿，隔离构造玩具；不接活P2/无LLM）

> 隔离玩具；无LLM/不接活P2/非她本人内驱/情感/依恋证据。`grounded_action_research.py`新增`post_harm_recovery_stats`；`tests/test_grounded_action_research.py` **26组全过**（新增伤害后恢复轨迹测试）。40 seeds×400步，p_harm=.45，初始F=.70，nocare/hard severe.8/soft g1/soft g3；对每次伤害事件记录下一步动作与首次重新explore的等待步数；全crash0、lowE0。utterance仍故意忽略（构造性）。

## 结果（40seeds汇总伤害事件）

| 策略 | 伤害事件 | 下一步explore | 下一步avoid | 下一步seek_care | 平均等待到explore | 10步内恢复explore |
|---|---:|---:|---:|---:|---:|---:|
| nocare | 553 | 0 | 550 (99.5%) | 0 | 20.19步 | 9.7% (51/525) |
| hard severe.8 | 704 | 0 | 169 (24.0%) | 530 (75.3%) | **14.40步** | **37.7%** (257/681) |
| soft g1 | 631 | 0 | 396 (62.8%) | 235 (37.2%) | 17.00步 | 16.1% (97/602) |
| soft g3 | 677 | 0 | 186 (27.5%) | 490 (72.4%) | 15.35步 | 25.7% (167/649) |

（无伤害后下一步explore；within_1/3/5对所有策略均为0/0/0；未在剩余窗口回到explore的episode：nocare28、hard23、g1 29、g3 28。）

## 解读（仅玩具）

- **短期回避/保护是跨策略的共同行为**：伤害后下一步0% explore、1/3/5步内也0% explore；nocare下一步几乎全avoid（550/553=99.5%），hard/g3在伤害后多数立刻seek_care（75.3%/72.4%），g1约37.2% seek_care、62.8% avoid。→照看模式不是受伤后继续冒险，而是更常转为求助；求助本身也是非语言动作选择（不靠词）。
- **照看加速重返探索（更早结束回避/保护期）**：平均等待到下一次explore：nocare20.19>g1 17.00>g3 15.35>hard14.40步；10步内恢复explore比例：nocare9.7%<g1 16.1%<g3 25.7%<hard37.7%。→求助降低fear（−.12）与tension（−.15），让状态更快落到可explore区域；**这解释了为什么照看越多harms越高的机制——不是不回避，而是回避/保护期更短、更早重新冒险**（相应总伤害事件553→631→677→704）。
- **tradeoff的“时间维度”**：均值/尾部harms增加并非照顾得差，而是**恢复得更快**（保护探/停滞也更少）；若想保护得更久，照看后立刻重返explore的节奏需要别的机制（例如保留更高caution、逐步暴露、或把care后的一段时间设为保护探而非直接explore）——当前手写动力学没有后效记忆，只是即时状态下降。此猜测未测试/不推广。
- 局限：40seed草稿、手写阈值/概率/反馈/0–1标量、固定p_harm、无真实信任学习/关系/延迟语言/后效记忆；**不是真实依恋/照看剂量或她本人内驱/行为证据**；未接活P2/无LLM/不可部署或诊断。26组grounded测试全过。

## P2审计（14:06:17）

- `ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.15GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 26组全过
```
