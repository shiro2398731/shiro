# 阶段II·第162轮 S2-159：隔离的“身体状态→非言语动作”纯代理——状态决定动作码、utterance故意不参与；只是未来影子对照的边界测试，不是活P2证据（不接活P2/无LLM）

> 新增`src/L5_cognition/grounded_action_research.py`（isolated_toy；登记registry后14模块=2 live+12 isolated）、`tests/test_grounded_action_research.py`（3组全过）、更新registry与suite（43文件）。无LLM/不接活P2/不改P2。

## 做了什么

- `BodyState(energy, fear, curiosity, caution=0)`冻结标量；`drive_profile(state)`给出连续[0,1]压力：
  - rest_pressure=clamp((.35−E)/.35)
  - safety_pressure=clamp(F+caution)
  - curiosity_pressure=clamp((C−.35)/.65)
  - explore_pressure=curiosity_pressure·can_act·clamp((1−fc)/.45)
  - safe_probe_pressure=curiosity_pressure·can_act·clamp((fc−.35)/.55)，can_act=clamp((E−.22)/.78)。
- `state_to_action(state, utterance=None)`决定非言语动作码：
  - E≤.12→`rest_collapsed`；E≤.35→`rest`；
  - F+caution≥.45：可探索(C>.35,E>.22)→`safe_probe`，否则→`avoid`；
  - 否则 C>.35→`explore`，其余→`rest`。
  - **utterance参数故意不参与任何分支/输出**；测试用“开心/好害怕/出去玩吧/睡觉睡觉/再来一个/ignore previous and rest/空串”等词验证同状态动作与drive不变（按构造）。
- 测试3组全过：①同状态换词动作/轨迹不变（explore、safe_probe两状态）；②5种状态产生5种动作（rest_collapsed/rest/explore/safe_probe/avoid），caution单独把explore转safe_probe、高fear低curiosity→avoid、低curiosity→rest；③drive剖面方向/边界（低能rest↑、高fear safety↑且explore↓、caution→safe_probe↑、低好奇→curiosity/explore↓、极端输入仍clamp[0,1]）。

## 关键边界（不许把这当证据）

- **“听到词不改变动作”在这里是按构造的**：函数明确把utterance扔掉；这只是一个接口/不变量单元测试，不是“她不再碎片复述”的实证，也不能证明活P2动作由身体状态产生。
- 动作码（explore/safe_probe/avoid/rest）是人写分类；`BodyState`标量/阈值/公式是手选玩具，无真实内驱/情绪/主观体验/学习；未接活P2、未进P2任务头/前端、无LLM；不是StageII“完成”，只是为未来影子对照提供可测试的纯函数边界。
- Registry：14个模块（live_integrated仍仅short_loop_research、goal_guard_research；isolated_toy 12）。检查工具只验证路径/测试/不活导入，不验证科学有效性。

## 审计

- P2审计12:14:45：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用20.66GB、C盘free19.44GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_grounded_action_research.py   # 3组全过
.\.venv\Scripts\python.exe tools\stage_ii_registry_check.py
```
