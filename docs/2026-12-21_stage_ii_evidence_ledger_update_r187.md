# 阶段II·第187轮 S2-184：证据台账同步severe_graded高痛苦才求助——高恐惧下≈旧graded缓解但成本约1/3、保住大半保护新奇；默认仍付小代价无收益、NOT free；grounded docs14→15/tests+1、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs14→15（加grounded_care_severe_graded.md）；tests加入test_severe_care_validation.py（1→2）；summary追加severe_graded（fresh100）：仅当fear+caution≥.60或tension≥.85时按care概率求助；高恐惧F.70/F.90 care.8缓解≈或胜旧graded（高F1.28/4.49 vs1.67/4.35 vs无照看11.05/23.41；unmet.097/.491 vs.133/.48 vs.649/3.356），care量约1/3、代价大幅降低（harms17.50/17.58 vs25.58/25.53；nov16.195/16.173 vs15.021/15.002；safe50.55/49.68 vs2.26/2.60；rests146.55/145.37 vs207.65/206.35；cares32.49/34.97 vs107.61/108.85）——明显更好的玩具折中；**NOT free**：默认起点仍小代价无缓解（harms14.76→18.15/nov16.63→16.20/safe69.09→47.27/rests105.43→147.32/cares31.31；高F/unmet不变）；severe.6更保守。仍手写阈值概率，非真实照看依恋剂量/她证据。测试断言docs=15/tests2/新文档/summary含Severe-only graded care与NOT free；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:01:30）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.44GB、C盘free20.76GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 前一轮push成功（`c6efb4e..740d4eb`积压清零）；本轮提交随后推。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
