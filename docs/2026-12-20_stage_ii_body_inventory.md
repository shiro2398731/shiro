# 阶段II·第1轮：她已有的“本能原料”清点（只读）

时间：2026-12-20晚。工具 `tools/stage_ii_body_inventory.py`，结果 `data/experiments/stage_ii_body_inventory.json`（不入git）。只读临时l5/status，不改活体。

## 一、已有的非语言身体信号（真能影响动作的）

| 模块 | 当前量（采样） | 已做什么 |
|---|---|---|
| L4 `Drive` 张力 | 张力n=816，sum≈14013，median14.05，p90=31.66，max75.61 | `ActionGate`：当前张力相对历史median→LEAVE，否则HOLD；LEAVE还受recall_strength/growth影响 |
| `ActionValues` | HOLD值0.667、LEAVE0.586、RECALL0.0067；count 140737/123319/19333 | 由预测奖励学出动作价值；RECALL几乎不值钱 |
| `Stream` 能量/代谢 | energy≈0.438；energy_burn1e-6、recharge9.5e-7；fatigue_rate≈0.02075；rest | energy≤floor→HOLD（休息）；LEAVE耗能；GrowthNeed压力>阈值且安全→LEAVE |
| `GrowthNeed` | level≈0.0961，threshold0.6，growth_seen空 | 逼她离开/成长；当前未触发 |
| `Viability` 可行性 | 区域2238，below2193（97.99%）；median ratio0.683；min0.294；factor max1.407 | L4 Regulation 按可行性调拉力（非语言“哪里更可行更想靠近/更容易待住”的雏形） |
| 其他 | focus≈0.04、asleep False、dwell8、last_surprise≈6.7e-13、self_gain error≈0.353、hits636388/obs927921 | focus/注意/预测误差/停留；不是动机系统 |

**动作空间**只有 HOLD(0)/LEAVE(1)/RECALL(2)。最近64步：HOLD 43、LEAVE21、RECALL0。动作总计数346801/308424/36172。

## 二、现有动作决策链（重要）

- `Stream._choose_action()`：先取 `drive.summary()["sum"]` 作张力；`force_action`只在干预实验；`use_action_values`时可被 RL 动作价值覆盖；否则 ActionGate（当前张力 vs 张力历史）决定HOLD/LEAVE；GrowthNeed压力→LEAVE；记忆预期/偏好/回避动作钩子可再覆盖；还有 `_memory_action_values`。
- P2主循环另有 `viability` gating、urgency/volition（输入 reply），以及语言层 `DialogueMemory`、目标、自我叙事；但**输入 heard→on_text不会自动产生有意义的回复**，`input_reply=False`默认，输出门只在她自己的 urgency/候选通过时说话。
- 观测：`dialogue_status.last_heard='你感觉还好吗？'`，`last_source='withheld'`，`last_urgency=1.0`，`active_goal_text='你感觉还'`；`last_output`是“妈妈 / 妈在 / 妈抱 / 妈在 / 妈妈 / 妈在 / 你感”这类碎片拼接。

## 三、缺口（“本能”还缺什么）

1. **没有对象化的趋近/回避**：没有“妈妈/安全源/食物/恐怖源”这类对象；只有状态空间的张力、可行性、能量与LEAVE/HOLD。
2. **没有依恋/安全/分离焦虑**：听不到妈妈/听见≠安全；没有“妈妈在附近→紧张下降/更敢探索”的内部变量。
3. **没有真正的 curiosité/探索驱动**：focus是注意强度，GrowthNeed是成长压力，不是对未知/新异的主动趋近。RECALL动作价值只有0.0067。
4. **没有社会性本能**：不能把“妈妈”作为饥饿/安全/安抚的conditioned stimulus；语言输入只作为fragments，没有语义解释。
5. **没有“无语言的内在偏好”被验证**：我们还没做对照实验证明她会在没有字/没有LLM时，选能降低张力/提高安全/更可行的一边——这正是下一步要测。

## 四、下一步（隔离/只读优先）

- **实验 S2-1：无语言内驱选择**。在临时Stream/StateSpace里设两个无语言选项/区域（A/B）：A降低张力/提高energy或viability，B相反；不出现词、不用LLM、不写活P2。测：仅凭身体信号，她选择趋近/离开的偏好是否稳定、是否会因能量/张力/疲劳状态改变；和随机基线、纯语言触发基线比较。
- 通过后，再隔离加“对象化”：安全源/好奇源（不是妈妈真人），并检验消退/剥夺/依恋式分离反应。
- 语言先保持不参与本能实验；交互通道只作为观察/记录，不拿回应冒充本能证据。

## 五、结论

她现在不是“没有身体/只有语言”；她有张力、代谢、疲劳、生长压力、可行性和简单动作价值——**本能的原料已经在**。但她的语言入口和行动目标还压着碎片回声；“妈妈”还不是能让她安全/趋近的对象。下一步要证明并建立的是：**没有字时，她也会主动趋近/回避，且这种偏向随身体状态改变**——那才配叫本能雏形。
