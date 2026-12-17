# 内部 NLI 判定器：1.3B 编码器表示（2026-12-18）

## 边界

- 外部 `IDEA-CCNL/Erlangshen-MegatronBert-1.3B-NLI`：**只作编码器输入**，取 last-layer mean-pool（2048 维）；
- 不使用外部 NLI 分类头做最终判断；外部头数字只是语言层诊断；
- 内部判定器：StandardScaler + MLP(512)，从零训练，仅用 OCNLI train 前 1200 条；
- 超参选择只用 dev101-1100；冻结100 只做最终审计。

## 结果

```text
dev101-1100：809/983 = 82.3%
frozen100：  82/99 = 82.8%（raw 82/100）

冻结逐类召回：
  entailment    28/32 = 87.5%
  neutral       28/36 = 77.8%
  contradiction 26/31 = 83.9%
```

均达到：总通过 ≥80%，每类 ≥60%。

## 分层归因

- 语言层诊断（外部 NLI 分类头）：110M+330M 集成冻结 79/99 = 79.8%；
- 内部认知层（本次）：冻结 82/99 = 82.8%，由她自己的 MLP 做出，未抄外部头标签；
- 没有用冻结100 调 MLP/选模型；选型依据 dev101-1100（h=128/512 dev 82.2–82.3%）。

## 复现

1. 下载 1.3B 编码器（HuggingFace 镜像，约 5GB）；
2. `tools/ocnli_internal_1b.py` 提取隐藏表示并训练内部 MLP；
3. `tools/ocnli_internal_report.py` 输出逐类报告。

约束：外部数据/编码器是外部知识和语言输入；推理/判断/记忆更新在她内部。
