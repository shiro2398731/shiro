# 外部词汇资源接入（2026-12-17）

## 来源

`https://github.com/guotong1988/chinese_dictionary`

仓库文件：`dict_synonym.txt`、`dict_antonym.txt`、`dict_negative.txt`。
README 仅标 Anti-996 badge，没有明确开放许可；**仅下载到本地 `data/lexicon/` 做评估，不随仓库分发**。

## 规模

```text
同义组：9995
反义对：541
否定词：1510
```

## 实现

- `src/L5_cognition/external_lexicon.py`：懒加载、缓存；
- `related(a,b)`：同组中左边独有词与右边独有词都存在才判相关；
- 单字词只有在该组有多字派生词时才参与（允许 擦/擦拭、抹/抹掉；禁止 安/抱）；
- 不改词典、不调用 LLM。

## 结果

```text
held-out1：21/22（仍有一组改写未通过）
held-out2：16/16（启用多字派生规则后）
```

但不能据此说开放域理解完成：词典是外部词法先验，推理层尚未建。

## 风险

- 同义组有多义/粒度问题；
- 单字规则是启发式；
- 语料不随仓库，需按来源文档重新获取。

## 后续上下位

从 PWN hypernym 指针 + COW 中文 lemma 生成 `dict_hypernym.txt`：63,630 对。已验证 `苹果是水果` 可由外部图谱推出。

## 版本与语境打分

- `VERSION` 与 `SOURCES` 元数据已写入加载器；
- `evidence(a,b)` 在同义组中按最长专有匹配打分，选最具体义组，不是只看布尔命中；
- 单字只在组内有多字派生时参与。

仍不宣称开放域理解：打分是词法层启发式，不是世界知识消歧。
