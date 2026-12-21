# 阶段II·第211轮 S2-209：证据台账同步慢恢复follow-up负结果——rest_gain变慢没救活能量缩放（.06仍被g1支配）；.03极慢恢复照看无高F/unmet缓解反而多付成本，首段休息2/4/7步；grounded docs27→28、tests8不变、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs27→28（加severe_slow_recovery_scaling_negative.md）；tests不变8；summary追加SLOW-RECOVERY FOLLOW-UP（40seed E=.15 F=.70 rest_gain .12/.06/.03）：慢恢复未救活energy缩放且照看缓解空间缩小；rest_gain .06 adaptive高F6.20/unmet.39=g1（6.20/.39）但harms17.00≈g3 17.02/cares25.15≈25.60→被g1支配；.03 nocare高F5.70/unmet.73，g1 5.78/.75/16.30、g3 5.85/.77/17.18、adaptive5.78/.75/16.90，照看无高F/unmet缓解反而多付harms/cares/rests；首段连续休息随恢复变慢延长2/4/7步；疲劳/恢复速度调节照看价值、持续低能下照看不值得；默认行为未改、负结果留档、构造玩具/非真实照看依恋剂量她证据。测试断言docs=28/tests8/新doc/summary含SLOW-RECOVERY FOLLOW-UP与slower recovery does NOT rescue energy-scaled gain；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（13:52:58）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.20GB、C盘free18.56GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍失败；待推`460aab4`/`0af9254`/`0a3d19f`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
