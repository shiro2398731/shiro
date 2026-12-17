# 外部开放域基准：OCNLI（2026-12-17）

## 数据

- 来源：`https://github.com/CLUEbenchmark/OCNLI`
- 下载：`https://raw.githubusercontent.com/CLUEbenchmark/OCNLI/main/data/ocnli/dev.json`
- 本地：`data/eval/ocnli_dev.json`（3,000 条 JSONL，约 1MB）
- 标签：`entailment / neutral / contradiction`（每条含 5 个标注，取 `label` 字段）
- 冻结规则：文件前 100 条、按原顺序，不根据答案调参；其中 1 条 gold 为 `-`，不计入可评分项（有效 99 条）

## 基线（非 LLM）

`tools/ocnli_eval.py`：仅字符二元组重叠 + 否定极性启发式。

```text
ocnli frozen100：37/100 = 37.0%
有效 99 条：37/99 = 37.4%
预测分布：neutral 95 / contradiction 3 / entailment 2
gold 分布：neutral 36 / entailment 32 / contradiction 31 / "-" 1
```

## 结论

这是真正的开放域外部 NLI，离 ≥80% 还有很大差距。
之前的自拟回归集 66/66 不作为验收；这里也没有把 OCNLI 样本塞进规则。

下一步：

1. 读 OCNLI 论文/开源基线，查非 LLM 的特征与词向量方法；
2. 用 train 集训练一个非 LLM/词向量分类器，dev100 只看一次；
3. 每次只报告，不改冻结标签。
