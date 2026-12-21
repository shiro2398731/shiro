# 阶段II·第232轮 S2-231：证据台账同步伤后刹车时长扫描——k≤20只是小修、k30非线性跃迁（nocare harms12.90→9.88/hard10.47→9.35/g3 10.75→9.43，是前20收益2.6–3.3倍）；rests/safe/nov跃升、cares/explore跃降；k30覆盖伤害后探索等待尾部（猜测未单测）/k>30未扫/非普适常数；非免费/40seed玩具；grounded docs40→41、tests13不变、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。用edit更新`docs/stage_ii_evidence_ledger.json` grounded条目：docs40→41（加harm_guard_duration_sweep.md）；tests不变13；summary追加HARM-GUARD DURATION SWEEP（40seed F=.70 p_harm=.45 k=0/6/10/15/20/30）：nocare-only post-harm harms13.82→13.80→13.72→13.43→12.90→9.88、nov16.67→16.72→16.77、rests105.7→138.1→208.8、explores30.5→28.6→21.6、safe73.1→77.6→93.2；hard+postcare30 harms10.90→10.93→10.82→10.68→10.47→9.35、高F.15全程、cares13.1→9.4→4.88、rests226.0→230.5→244.3、explores24.15→23.07→20.80、safe86.4→89.3→94.78、nov16.64→16.70→16.78；g3+postcare30 harms11.15→11.12→11.12→10.93→10.75→9.43、cares11.75→8.1→3.52、rests205.3→214.04→237.28、explores24.8→23.62→20.93、高F.85全程。k≤20收益小，k20→30降幅为k0→20全部收益2.6–3.3倍（nocare3.02 vs.92、hard1.12 vs.43、g3 1.32 vs.40），并伴随rest/safe/nov跃升、cares/explore跃降；机制猜测（未单测）：k30覆盖伤害后探索等待尾部~14–20+步，从而大量改explore为safe_probe；k30是网格跃迁点、非普适常数、k>30未扫；仍非免费/构造玩具/非真实依恋她证据。测试断言docs=41/tests13/新doc/summary含HARM-GUARD DURATION SWEEP与k30 is a grid transition point；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（14:46:39）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用17.24GB、C盘free18.31GB；index42B/archive5,290,979,296,000?原文5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- 全套59/59过（132.58s；S2-230已push`58e1b0a`）。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
