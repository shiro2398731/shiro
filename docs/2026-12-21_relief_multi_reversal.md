# 阶段II·第105轮 S2-102：陈旧bonus效率学习在多次环境反转下的跟踪（A→B→A→B；隔离玩具，不接活P2）

> 隔离玩具；无LLM/不接活P2/非她本人内驱证据。`relief_efficiency_research.py`新增`env_schedule`（多次切换）与`relief_log`（供测试按阶段统计）；`tests/test_relief_efficiency_research.py` 6组全过（新增四段反转测试）。20 seeds×400步，每100步切换环境；参数沿用S2-101候选K=3/explore_prob=.12/staleness_weight=.15。

## 结果（20 seeds平均安抚次数/块；环境定义：A=轻安抚高效10 vs重4；B=重安抚高效10.67 vs轻2）

| 块（步） | 环境 | 重安抚次数 | 轻安抚次数 | 多数方向 |
|---|---|---:|---:|---|
| 0–99 | A | 2.5 | **19.5** | 轻（正确） |
| 100–199 | B | **12.1** | 3.1 | 重（正确） |
| 200–299 | A | 6.8 | **10.6** | 轻（正确，较不果断） |
| 300–399 | B | **12.0** | **3.0** | 重（正确） |

- 全部20seeds合计：低能步0、总崩溃0；平均终能量.981、终张力.211；期末效率H10.67、L2.67（最后环境B：重高效）。
- 方向每块都跟随环境切换（A→轻、B→重、再A→轻、再B→重）；但第3块（回到A）轻10.6 vs重6.8，优势比首次A小（19.5 vs2.5），说明**反复切换时适应仍有滞后/探索成本**，并非瞬间完美。固定seed可复现（前轮验证）。
- 测试6组：4块多数方向、低能0/无崩、平均E≥.95/T≤.25（个别seed离散）、期末效率方向；均通过。

## 边界/意义（仅玩具）

- 机制上：在效率学习里保留最近样本窗口+陈旧动作复测bonus，可跟踪反复变化的成本结构；不是只适应一次反转/死守旧经验。
- 局限：仅两个情绪缓解动作、二值切换/每100步固定、20seeds、K3/eps12/weight.15手选、未测噪声/渐进变化/多动作/延迟后果/多需求；上限效应（高张力/未满足0），个别seed离散；不能当部署值或她本人内驱/主观体验证据，未接活P2/未调LLM。

## P2只读简查（11:02:46）

- child PID31720 WS0.16GB、OS可用20.65GB、alert green；health ok/age1.0s/errors0/modules_ok true、active空；turns4仅seed heard、evicted1158不变、recalls0/archive0、last_output空；archive mtime10:27:59、index42B mtime10:46:11不动。根因修复+静默闸持续稳定；真实用户输入窗口未测；push重试仍失败，本地待推累积。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_relief_efficiency_research.py   # 6组全过
```
