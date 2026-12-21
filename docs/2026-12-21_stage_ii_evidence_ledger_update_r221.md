# 阶段II·第221轮 S2-220：证据台账同步保护窗——k30正面非免费折中（harms/high-fear低于nocare/k0、nov≈nocare，但rests↑/explores↓）；100seed全网格BAD0；grounded docs31→34/tests9→10、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs31→34（加post_care_protection_window.md、post_care_protection_boundary.md、protection_boundary_100seed_validation.md）；tests加入test_severe_protection_boundary_validation.py（9→10）；summary追加POST-CARE PROTECTION WINDOW：k≤6近乎惰性，k≥10起效、k10→60在所测网格单调；F=.70中危k30：hard harms17.60→10.90<nocare13.82、高F.95→.15、nov16.19→16.64≈16.67、safe51→86.4、rests145.5→226.0、explores38.8→24.2、cares32.5→13.1；g3 harms16.93→11.15、高F1.62→.85、nov16.66、safe85.1、rests205.3、explores24.8、cares11.75；g1 harms15.78→11.53、高F4.12→3.30、nov16.68、rests181.5、explores25.6、safe83.6。100seed边界网格（danger .2/.45/.7 × fear .1/.3/.5/.7/.9 × energy .15/.5/.8，hard/g3共22单元）**all-cell BAD=0**：harms<nocare且<k0、高F≤k0、nov>nocare−.35、safe>k0；但每格rests>nocare/k0且explores<nocare/k0。低危.2 nocare harms10.15/高F8.63/nov18.87/rests239.2/explores49.7；hard k30 9.13/.29/18.62/278.7/44.6；g3 9.31/.92/18.67/271.2/45.6；高危.7 nocare15.36/13.42/15.69/46.8/21.8；hard k30 11.63/.29/15.83/193.6/16.3；g3 11.88/.96/15.84/170.7/16.7；F=.10无高F可降 nocare14.76/高F.24/nov16.63/rests105.4/explores32.3→hard k30 11.86/.24/16.55/220.3/25.8；深疲劳E=.15 k30高F2.30/3.17未清零。→正面稳健但非免费：更多休息/保护探、更少危险探索/cares；高危收益大/新奇可反超，低危收益小、活动/休息代价占比更明显；k30只是网格折中非唯一最优；构造玩具/非真实依恋剂量她证据。测试断言docs=34/tests10/新docs/summary含POST-CARE PROTECTION WINDOW与all-cell BAD=0；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（14:19:09）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用16.98GB、C盘free18.55GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套56/56过（108.08s；S2-219已push`c254912`）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
