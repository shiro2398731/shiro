# CMRC2018 句检索诊断（2026-12-18）

冻结 dev100，标准答案是否落在检索句：

```text
bigram 问题相似度 top1：76/100
bigram top2：85
bigram top3：88
bigram top5：90
字符 TF-IDF（train 拟合）top1：50/100（更差）
```

结论：top1 上限 76，top2/3 有提升空间；TF-IDF 不适合替代。
下一步内部 span 阅读器应在 top-k 句上训练/评分，而不是只改检索。

## oracle 上界（答案落在检索句即满分）

```text
top1 F1上界 0.76
top2 0.85
top3 0.88
```

所以 F1≥65 理论可行；当前40.9主要是内部 span/边界判定弱，而不是检索完全封死。
