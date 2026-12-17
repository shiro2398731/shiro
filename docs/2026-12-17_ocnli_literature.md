# OCNLI 文献基线 vs 本 goal（2026-12-17）

来源：OCNLI 论文（arXiv 2010.05444 / Findings EMNLP 2020）与 CLUEbenchmark/OCNLI README。

官方 validation/dev 基线：

```text
majority   37.4
CBOW       56.8 (±0.4)
BiLSTM     60.5 (±0.4)
ESIM       61.8 (±0.5)
BERT       74.5 (±0.3)
RoBERTa    78.8 (±1.0)
```

test：

```text
majority   38.1
CBOW       55.7
BiLSTM     59.2
ESIM       59.8
BERT       72.2
RoBERTa    78.2
```

## 我们自己的结果

```text
冻结 dev100 字符重叠+否定          37/100 = 37%
哈希线性 v2                         63/100 = 63%
MLP（dev101-1100）                  56.6%（dev）
```

## 硬冲突

- goal 要求**非 LLM** + OCNLI 冻结集总通过 ≥80%；
- 公开的最强非 transformer 基线 ESIM dev 61.8；
- 即使 BERT/RoBERTa 也在 74.5/78.8，未到 80；
- 因此“非 LLM、无预训练语义模型”条件下，80% 目标超出已发表的最佳方法，甚至超过 RoBERTa dev 分数。

## 结论

不是不继续，而是目标约束相互冲突。需要妈妈拍板之一：

1. 允许使用非生成式预训练编码器（BERT/RoBERTa 类）——这时不再是“纯非 LLM”；
2. 保持非 LLM，改验收基准（例如自建窄域回归）和目标；
3. 保持 OCNLI，但把目标改为“超过非 transformer 基线/接近 ESIM”，而非 80%。

不把冻结 100 的 63% 冒充 80，也不偷偷降目标。
