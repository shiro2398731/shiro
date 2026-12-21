# 阶段II·第196轮 S2-194：证据台账同步soft severe gain——默认白付保费比硬severe小；高痛苦下gain1/2/3给连续缓解-代价档位，g1低保费部分缓解、g3≈硬severe缓解但成本低（仍无免费最优/非真实依恋她证据）；grounded docs18→20/tests4→5、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs18→20（加severe_soft_gain.md、severe_soft_100seed_validation.md）；tests加入test_severe_soft_validation.py（4→5）；summary追加SOFT SEVERE GAIN（fresh100）：默认无痛苦无缓解，g1保费小于硬severe（harms16.50 vs18.15、cares16.25 vs31.31、rests125.77 vs147.32、safe58.06 vs47.27、nov16.393 vs16.196；仍高于无照看harms14.76/低于safe69.09）。F=.70：g1高F11.05→5.00/unmet.649→.328（harms15.76仅比无照看+1.89、safe62.03）；g2高F2.84/unmet.207；g3高F1.86/unmet.143≈硬severe1.28/.097但harms16.73<17.50/safe55.36>50.55/cares26.11<32.49/nov16.303>16.195（残余高F仍+.58）。F=.90：g1高F23.41→9.23/unmet3.356→.883、harms15.71（+2.21 vs无照看、硬severe17.58）；g3高F6.29/unmet.524 vs硬4.49/.491，harms16.69<17.58/nov16.269>16.173/safe55.39>49.68。→连续relief-cost曲面、默认保费更低，但仍无免费最优（g1只部分缓解、g3更贵且残余多于硬severe、默认仍小保费）；构造玩具/非真实依恋剂量她证据。测试断言docs=20/tests5/新docs/summary含SOFT SEVERE GAIN与continuous relief/cost surface；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:19:07）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用18.23GB（较上轮降约1.4GB但仍充足）、C盘free20.40GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push上轮成功（`ab35287..fa14cc2`）；本轮提交随后推。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
