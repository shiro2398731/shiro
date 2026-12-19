# 覆盖 → 学习能力/空间：阶段总览（2026-12-19）

## 阶段 A：新增覆盖

### 已通过（新增2类）
- **ChnSentiCorp 酒店评论情感**（二分类）：内部字符TF-IDF+LogReg；dev 90.9%，冻结100 91/100；预注册目标≥80；通过。
- **weibo_senti_100k 微博情感**（二分类）：同上；dev 97.6%，冻结100 99/100；目标≥80；通过。

### 未达
- TNEWS 新闻主题：字符TF-IDF 54、QA编码器mean 43–46、CLS 34–37、LinearSVC 50；目标65。
- IFLYTEK 应用分类：字符TF-IDF/SGD55、QA mean34、LinearSVC56；目标65。
- C3 多选阅读：词面48、QA隐藏内部44、TF-IDF 28；目标65。

仍需第3个新任务通过（或调整目标/换任务），阶段A未complete。

## 阶段 B：学习能力/学习空间 primer

- 顺序学习 LCQMC→AFQMC：A .681→.656→.637，遗忘 .019；样本效率A n=500 .563→n=3000 .681。
- 语言感受器持久 registry：chid_idiom_v1、v2（校验通过）；只保留两个；GC脚本 tools/checkpoint_gc.py。
- 任务级持久 registry：版本/manifest/sha/校验/回滚/容量；已登记 lcqmc_internal_v1、ocnli_internal_v1（约17MB/100MB）。
- P2健康只读接入 modules（modules_ok=true）。

## 当前成绩

```text
已过：OCNLI 82.8% | LCQMC 85% | CMRC F1 65.2%
新过：ChnSentiCorp 91% | weibo_senti 99%
未达：TNEWS 54/65 | IFLYTEK 55/65 | C3 48/65
旧缺口：WSC 62/70 | CHID 内部41/70 | AFQMC 58/80
```

边界不变：编码器只作语言感受器，最终判断/推理由内部模块；未按冻结调参、未抄外部任务头。


## 更新：THUCNews 第3个新任务通过

- ChnSentiCorp 91%、weibo_senti 99%、THUCNews 100%（各自冻结100）；阶段A新任务通过达到3个；TNEWS54/IFLYTEK55/C3 48仍是未达的额外任务。
- 阶段C固化仍blocked（无外部编码器OCNLI学生最好58/100，依赖编码器82.8%）。
