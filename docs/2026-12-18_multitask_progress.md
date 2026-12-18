# 多任务汉语理解进度（2026-12-18）

| 任务 | 冻结集 | 外部语言层/基线 | 内部最好 | 目标 | 状态 |
|---|---|---|---|---|---|
| OCNLI | dev前100 | 110M+330M NLI编码器头集成79.8% | MLP on 1.3B hidden 82.8% | ≥80%，类≥60% | 通过 |
| LCQMC | test前100 | 字符1–3gram逻辑回归85% | 内部字符哈希85% | ≥80% | 通过（dev1000仅69.8%） |
| CMRC2018 | dev前100 | 词面句检索EM2/F1 22.2% | QA编码器hidden + 内部span头 EM45/F1 65.2% | F1≥65 | 通过 |
| AFQMC | dev前100 | 内部字符哈希56% | 56% | ≥80% | 未达 |
| WSC | dev前100 | 多数类58%；内部span特征62% | 62% | ≥70% | 未达 |
| CHID | dev前100空 | 成语MLM零样本27%；内部MLM+词法26% | 22–26% | ≥70% | 未达 |

## 边界

- 外部编码器只输出隐藏态/语义信号；不调用其任务分类头。
- 内部头只用 train/dev 训练/调参；冻结100只最终审计。
- LLM 不参与内部判断（此任务未调用任何生成式LLM）。

## 复现入口

- OCNLI：`tools/ocnli_internal_1b.py`、`tools/ocnli_internal_report.py`
- LCQMC：`tools/lcqmc_train.py`
- CMRC：`tools/cmrc_reader_qa4.py`
- AFQMC：`tools/afqmc_train.py`
- WSC：`tools/wsc_span_tokens.py`、`tools/wsc_span_cos.py`（后台长训练）
- CHID：`tools/chid_semantic.py`、`tools/chid_mlm_rank.py`
