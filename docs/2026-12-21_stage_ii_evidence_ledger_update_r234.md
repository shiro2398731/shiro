# 阶段II·第234轮 S2-233：证据台账自纠——撤销“k30非线性阈值/网格跃迁点”表述，改为平滑递减曲线；补k20/25/30/35/40/60 harms与代价；登记correction文档；grounded docs41→42、tests13不变、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：将旧句“k30 is a grid transition point, not a universal constant; k>30 unswept.”替换为**CORRECTED S2-232**：S2-230的k30突变是粗网格（缺k25/35/40）假象；k=20/25/30/35/40/60为平滑递减曲线——nocare-only harms12.90/11.22/9.88/8.75/8.07/5.90；hard+postcare30 10.47/10.10/9.35/8.38/7.92/5.72；g3+postcare30 10.75/10.28/9.43/8.38/7.90/5.72；rests/explores/safe/avoids平滑单调；k20→25已实质降harms（.37–1.68）；k60仍改善harms/novelty（nov16.96）但极保守（nocare rests251.65/explores13.03/avoids22.15、hard/g3 cares≈1，safe探几乎替代冒险explore）——**k30不是离散阈值/唯一甜点，k30不是普适常数，k>60未扫，非免费**。docs41→42（加harm_guard_duration_correction.md）；tests不变13；summary中HARM-GUARD DURATION SWEEP保留但紧随CORRECTED段落。测试断言docs=42/tests13/新doc/summary含CORRECTED S2-232、k30 is NOT a discrete threshold、coarse-grid artifact（旧grid transition断言移除）；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（14:50:39）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.25GB、C盘free18.32GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套59/59过（131.70s；S2-232已push`55cc488`）；grounded测试33组过。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
