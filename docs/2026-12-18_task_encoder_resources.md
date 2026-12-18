# 中文 WSC/CHID 外部权重检索（2026-12-18）

- HuggingFace 镜像搜索 `wsc`：均为英文 WSC 权重（T5/BERT/RoBERTa），无中文 WSC。
- GitHub `ZhiyaoWen999/chinese-coreference-resolution`：中文 WSC 微调代码与说明（平均约80%），README 没有权重下载链接；只提供训练流程。
- HuggingFace `chid` 搜索没有 CHID 分类模型。
- HuggingFace `idiom` 搜索到 `mmdjiji/bert-chinese-idioms`（fill-mask）和 `mmdjiji/gpt2-chinese-idioms`（text-generation）；不是 CHID 微调分类器。未使用生成式模型。

结论：WSC/CHID 仍缺适配的非生成式编码器权重/更多训练数据；内部当前最好 WSC 62%、CHID 22%。未降目标。

- 复核 WSC 仓库 `trained/ea_1-cosine_softmax/`：只有 `matric.tsv`（指标），没有模型权重；releases 为空。没有现成 WSC 编码器权重。

- CLUE 官方只提供基线与通用预训练模型，无 WSC/CHID 任务微调权重；ChID 仓库也只提供代码/训练流程。

- 2026-12-18 晚：尝试加载 `hfl/chinese-roberta-wwm-ext` 作为 WSC backbone，hf-mirror 连接失败、本地无缓存；未训练。
