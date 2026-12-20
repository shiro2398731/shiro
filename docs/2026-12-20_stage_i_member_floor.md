# 阶段I：平衡候选——高惊讶区保底2成员，其余还给普通区

## 问题

两种清理都不平衡：
- `recency`：高惊讶旧区成员被清空；
- `protected25`：高惊讶区成员全留（即使有8个），普通区可能一个不剩。

候选 `enforce_members_protected_floor`（study only，未接terrain）：
1. 超预算时先削保护层（top25% peak）**超出2个的多余成员**（低peak优先）；
2. 再按最久未访问清普通区（可清空）；
3. 仍不够才削保护层低于2的成员（fallback）。
目标：**高惊讶区至少留2个线索，同时尽量让普通区还有成员**。

## 合成结果（200区×8成员，20seeds；高惊讶=top25% 50区）

`old_vivid`（高惊讶且老）：

| 成员预算 | 策略 | 高惊讶有成员/50 | 高惊讶成员数 | 普通区有成员/150 | 总成员 |
|---:|---|---:|---:|---:|---:|
| 75% | recency | 25.2 | 202 | 124.8 | 1200 |
| 75% | protected25 | 50 | 400 | 100 | 1200 |
| 75% | **protected_floor2** | **50** | **100** | **138** | 1200 |
| 50% | recency | 2.8 | 22 | 97.2 | 800 |
| 50% | protected25 | 50 | 400 | 50 | 800 |
| 50% | **protected_floor2** | **50** | **100** | **88** | 800 |
| 25% | recency | 0 | 0 | 50 | 400 |
| 25% | protected25 | 50 | 400 | 0 | 400 |
| 25% | **protected_floor2** | **50** | **100** | **38** | 400 |

orthogonal/recent_vivid同样：floor2 在所有预算保住高惊讶50/50（各区2个），普通区有成员数高于或等于protected25（orthogonal 25%：floor2普通38 vs protected25 0；recent 25%：38 vs0）；recency在old_vivid低预算会丢光高惊讶成员。完整表在结果JSON。

## 真实快照结果（临时l5副本，高惊讶=top10% 218区）

| 成员预算 | 策略 | 高惊讶有成员/218 | 高惊讶成员数 | 有成员区总数 | 普通区有成员 |
|---:|---|---:|---:|---:|---:|
| 8000 | recency | 25 | 644 | 371 | 346 |
| 8000 | protected25 | 34 | 891 | 361 | 327 |
| 8000 | **protected_floor2** | **34** | **68** | **414** | **380** |
| 6000 | recency | 24 | 626 | 238 | 214 |
| 6000 | protected25 | 34 | 891 | 223 | 189 |
| 6000 | **protected_floor2** | **34** | **68** | **287** | **253** |
| 4000 | recency | 17 | 497 | 114 | 97 |
| 4000 | protected25 | 34 | 891 | 122 | 88 |
| 4000 | **protected_floor2** | **34** | **68** | **144** | **110** |

- 真实里floor2和protected25一样保住了现有全部34个有成员高惊讶区（每区2个代表成员），但**普通区有成员更多**（B6000 253 vs189 vs recency214；B4000 110 vs88 vs97），总成员仍被预算约束。
- 高惊讶成员数floor2是68（34区×2）而不是891（protected25全留）；如果只求“线索在不在/能不能多线索消歧”，2个也许比保存全部8个更划算——但k=4多线索需要至少4个，floor=2不足；需要妈妈定K（2或4）。
- 184/218 高惊讶区当前无members，任何策略无法补回；floor2只保护现有的34个。

## 含义/推荐

- 这是比“recency vs protected25”更平衡的第三选项：**给高惊讶区保底K个代表成员，其余成员预算还普通区**；
- K的选择：K=2可保线索存在；若要支撑之前多线索k4高精度，需K≥4（预算要更多）；K=4 vs K=2可在下一步隔离测；
- 仍未接运行terrain：`enforce_members_protected_floor`是你可选的清理方案，需妈妈/设计拍板、备份/影子/回滚后再上线；
- 测试：`tests/test_memory_research.py` 9/9（新增floor2案例）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_i_member_floor.py
.\.venv\Scripts\python.exe tests\test_memory_research.py   # 9/9
```
结果JSON：`data/experiments/stage_i_member_floor_results.json`（不入git）。
