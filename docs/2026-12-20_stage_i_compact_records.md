# 阶段I：compact笔记本记录在真实live区上的实际存储账单

## 做了什么

- 只读临时 l5 副本，取出523个有members的live区域。
- 用研究候选 `compact_region_record(attr, max_members)`（`memory_research.py`）生成候选记录：
  - 保留 `_peak_surprise`、完整质心mu(128维)、scale、访问统计等；
  - `members` 只选 ≤max_members 个diverse代表成员（medoid + 最远点）并转换成list；
  - JSON UTF-8 实测字节；不是只算float32原始张量。
- 没有写真实folded/ExternalMemory；没有接运行时。

## 实际结果（523个有成员的live区域）

| 每区最多成员 | 实际记录数 | 总JSON字节 | 平均B/条 | 0成员/平均成员数 | peak存在 |
|---:|---:|---:|---:|---:|---:|
| 0（只摘要含mu/peak） | 523 | 1,512,712 | 2,892 B | 0 / 0 | 523/523 |
| 2 | 523 | 4,185,207 | 8,002 B | 523有成员 / 均值1.998 | 523/523 |
| 4 | 523 | 6,848,457 | 13,095 B | 523有成员 / 均值3.989 | 523/523 |

同期 raw member float32 仅 **535KB（r2）/1,068KB（r4）**；JSON文本（mu/成员的全精度数字）约是raw的7.5倍。

## 观察/修正

1. **存储账单要按实际序列化算**：之前成员预算研究报的是 raw float32 成员字节（256成员≈131KB、1044成员≈534KB）；如果按当前JSON字段格式保存全记录，r2均值8KB/条，实际会大得多（例如128个高惊讶区×~8KB≈1MB，而非131KB）。
2. **只给高惊讶/活跃区存2个成员是现实可行的小开销**：到约128–256个区 ≈1–2MB（JSON实测），相对当前45.6MB笔记本不大；但如果给全部16826条历史记录都存r2则粗估~134MB、r4~220MB，必须只对**被折时仍重要/活跃或高惊讶**的区域保存，并做成员/字段压缩。
3. **格式优化空间大**：
   - 当前JSON浮点数冗长（mu128维、成员128维全精度）；float16/uint8/二进制npz可显著缩；
   - 只需给每个区域保留少量代表成员（r2–4 diverse），不必全量64；
   - 摘要里可去掉未用元字段（members为空数组而非None等）。
4. **peak已能保存**（523/523），成员也能保存（r2/r4），候选记录/测试6/6通过；但这是研究函数，不是运行时ExternalMemory。
5. 没有证据证明这些在线会“想起”；这是离线可回忆性/存储账单研究；需要在隔离动力学里进一步验证再接活P2，且改代码前要评审+回滚方案。

## 复现

```powershell
.\.venv\Scripts\python.exe tests\test_memory_research.py       # 6/6
.\.venv\Scripts\python.exe tools\stage_i_compact_records.py
```
结果JSON：`data/experiments/stage_i_compact_records_results.json`（不入git）。
