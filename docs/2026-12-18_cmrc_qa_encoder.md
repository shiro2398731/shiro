# CMRC2018 QA 编码器 + 内部 span 阅读器（2026-12-18）

- 语言输入：`uer/roberta-base-chinese-extractive-qa` 的隐藏态（约 421MB，只用编码器；**未使用外部 QA 头/答案**）
- 内部模型：train 1200 问的 start/end token 逻辑回归，只训练她自己的阅读头
- 冻结 dev100 最后评估

```text
330M NLI 编码器：EM 10.0%  F1 36.0%
1.3B NLI 编码器：EM 15.0%  F1 40.9%
QA 编码器 330M：  EM 32.0%  F1 57.4%
目标 F1 ≥65（尽量）→ 仍差 7.6 点
```

QA 预训练表示确实更适配抽取式阅读；下一步增加 train/MLP 或换更大 QA 编码器。仍未达目标，不标完成。
