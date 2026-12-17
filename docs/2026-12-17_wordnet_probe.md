# Chinese Open WordNet 探测（2026-12-17）

## 来源

`asmexcaliburwoods/omw` 中 `cmn.zip`（Git LFS，media URL）：
- `cmn/cow/LICENSE`：Chinese Open WordNet，Francis Bond / Shan Wang，2013–2014；
- `wn-data-cmn.tab`：2.5MB，格式为 `synset\tcmn:lemma\tword`；
- `cow-not-full.txt`：synset→lemma；
- `cow2tab.py`：转换脚本。

## 检查

```text
wordnet 连接词：未找到 hypernym 记录
cow-not-full.txt：只有 synset 和 lemma
```

这个包不包含可用的 hypernym 指针表，不能直接当上下位资源。

## 处理

- 不把同义词/lemma 当上下位；
- `external_lexicon.load_hypernyms()` 保留 `dict_hypernym.txt` 接口，当前 0 条；
- 推理引擎的上下位仍来自显式 `is-a` 事实/全称规则；
- 外部上下位资源需要另找带 hypernym 指针的 WordNet/HowNet 包。

## 当前状态

```text
synonym groups 9995
antonym pairs 541
negative words 1510
hypernym pairs 0
reasoning 10/10
```

## 后续：已生成上下位表

用 PWN `data.noun` 的 `@/@i` hypernym 指针 + COW `wn-data-cmn.tab` 的 synset→lemma，生成 `data/lexicon/dict_hypernym.txt`：**63,630 对**。

验证：`ReasoningEngine().entails("苹果是水果") == True`；`狗是动物` 仍 false（COW 无对应中文 lemma，未硬补）。

来源：Princeton WordNet（NLTK data 包）+ Chinese Open WordNet；仅本地评估。
