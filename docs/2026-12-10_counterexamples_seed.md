# External counterexample seed (not proof)

This is a seed registry, not an external counterexample library. The source is
our own design review; external validation is still missing.

| id | phenomenon | five-question / class hypothesis | status |
|---|---|---|---|
| X1 | 习惯化：同一预测错误反复出现 | II 保持 + VII 固化 + IX 元操作 | unverified |
| X2 | 回忆失真：提取时重建出原痕迹没有的细节 | VII 提取 + III 变换 + V 赋值 | unverified |
| X3 | 反事实污染：想象内容被当成观察 | VI 生成 + V 来源归属 + I 门控 | unverified |
| X4 | 冲突打断：两个处理目标互斥 | IX 冲突检测 + 调度抢占 | unverified |
| X5 | 遗忘：旧结构无法提取 | VII 衰减/遗忘 + IV 线索匹配 | unverified |

## Required fields for a real external case

- phenomenon
- five-question answers
- class decomposition
- destination
- failure mode
- source/citation

None of these are marked verified; `coverage.py` must not treat this seed as
semantic proof.
