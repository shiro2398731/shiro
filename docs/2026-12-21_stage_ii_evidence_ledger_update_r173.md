# 阶段II·第173轮 S2-170：证据台账同步care 100seed复核与硬阈值悬崖——明确“care_available只是≥.5硬门、非连续剂量/不能外推”；grounded docs6→8、总12条不变

> 只读登记/校验更新；不改活P2/无LLM。更新`docs/stage_ii_evidence_ledger.json`与`tests/test_stage_ii_evidence_ledger.py`：grounded条目docs6→8（加care_mode_100seed_validation.md、grounded_care_availability_cliff.md）；summary补100seed方向（F=.70旧模式harms13.87→26.01/nov16.62→14.96/safe74.02→0；默认旧模式harms14.76→26.08/nov16.63→14.99；新模≈无照看但care~1.25次/400步无恐惧缓解；高张力新模cares5.9轻微安抚）与**CRITICAL caveat**：care_available只作≥.5硬门+固定反馈，40seed悬崖测试.0/.40/.49全同无照看、.50/.60/.80/1.0全同全量；默认distress_first .49→.50 novelty16.61→14.93、harms14.78→26.30、cares0→108.83、safe68.7→0——是策略设计产物，不是真实照看剂量/依恋质量，非真实内驱/行为。测试断言docs=8、两新文档、summary含hard >=.5 gate/design artifacts/NOT real dose-response；总台账仍12条（5 fresh100/5 mixed/2 eng），live仍仅两守卫。

## 审计（12:36:06）

- P2：`ok=true`、critical/warnings=[]；WS0.17GB、OS可用19.40GB、C盘free21.25GB；index42B/archive5,290,979,296B未变；turns4/evicted1158/recalls0/active空。真实用户输入窗口未测。
- push仍连接失败；待推本地提交：`c73cf0d`/`0c380d7`/`9c5912d`/`ee9574e`/`f3932ad`/`c80d406`/`bfc36da`/`623fa1e`/`5106db3`/`e0d04d4`+本轮。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_ii_evidence_ledger_check.py
.\.venv\Scripts\python.exe tests\test_stage_ii_evidence_ledger.py   # 2组全过
```
