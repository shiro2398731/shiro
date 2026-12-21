# 阶段II·第213轮 S2-211：证据台账同步最低能量求助门槛负结果——抬minE把低能照看几乎关掉，缓解大失却只省很少；E=.80设到日常能量几乎无缓解仍付成本；不推荐/默认.35未改；grounded docs28→29、tests8不变、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs28→29（加severe_min_energy_negative.md）；tests不变8；summary追加MINIMUM-ENERGY CARE GATE NEGATIVE（40seed care_min_energy .35/.50/.65/.80，soft g1/g3，初始F=.70）：E=.15 gain1高F4.00→6.03/6.10（≈nocare6.10）、gain3 3.70→6.03/6.17、unmet.23→.34，仅省harms~.15-.3/cares~.5-1.3；E=.50 minE.50几近消除缓解（gain1高F4.38→8.72、gain3 2.52→8.55，均≈nocare8.75；unmet.32/.20→.51/.50），只省harms~.27-.43；E=.80 minE.50与默认.35相同、.65略差、.80几乎无缓解（高F≈10.1/unmet≈.59，近nocare）却仍cares14.57/23.10、harms>nocare。抬minE不是有效省成本、不推荐、默认.35未改；构造玩具/非真实照看依恋剂量她证据。测试断言docs=29/tests8/新doc/summary含MINIMUM-ENERGY CARE GATE NEGATIVE与raising the minimum energy before seeking care is a bad trade；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:58:05）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.12GB、C盘free18.56GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`460aab4`/`0af9254`/`0a3d19f`/`c1e08ee`/`581cb5a`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
