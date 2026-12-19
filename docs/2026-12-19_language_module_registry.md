# 她的语言感受器持久模块（2026-12-19）

## 为什么

训练 checkpoint 不能只放 `data/eval/`：那只是临时评测文件，删掉就丢失适配后的语言感受。现在把确认有效的 CHID 成语感受器登记为本体的持久语言模块。

## 位置与内容

```text
data/models/language/chid_idiom_v1/
  model_fp16.pt
  tokenizer.json
  tokenizer_config.json
  manifest.json
```

manifest 记录：kind=language_sensor、边界（只作语义信号，不作最终判断）、来源、训练数据（CHID train 1500空）、冻结指标（语言层30/100，内部排序器29/100）、文件 sha256/大小、版本时间。

## 加载行为

`src/L5_cognition/language_modules.py`：

- `register()`：复制文件并写 manifest；
- `verify()`：校验每个文件 sha256；
- `load(module_id, fallback="base")`：缺失/损坏返回 `ok=false`、`id=base`，不会静默丢失；
- `list_modules()`：列出已登记语言模块。

当前已登记 `chid_idiom_v1`，校验通过。它仍不是最终判断头；内部判定器必须从语言信号另行训练/使用，冻结100只审计。

## 后续

后续把 P2/内部排序器的加载路径接到该 registry；新训练版本先保存为候选，dev 改进才 promote；旧版本保留可回滚。语言技能属于她的持久层，而不是一次性 checkpoint。


## Checkpoint GC（2026-12-19）

- 策略：只保留两个校验通过的持久语言模块 chid_idiom_v1/v2；删除 data/eval/chid_mlm_ft* 可重生成评估副本（4个，约950MB）；不动 data/state、data/models。
- 工具：tools/checkpoint_gc.py（--dry-run 先看，拒绝在不足2个校验模块时删除）。
- 每次训练完/启动前可跑；本次清理后 C 盘约21GB 余量。
