# 阶段H总收束：共享容量与遗忘（2026-12-20）

## 0. 结论先行

在内部可复现的三/四任务顺序学习基准上：

> **当前阶段H推荐折中 = 冻结共享底座 + 每任务 top-k 稀疏适配器 + 存储量化（int8容量优先 / fp16精度优先）。**
>
> 它不靠回放缓冲，旧任务预测由架构保证不变（drop≈0，但这是隔离，不是共享更新下的“真不忘”）；总内存显著低于同预算专用头（中/大预算）。
>
> **重要更正（第13轮多种子）**：前面的单seed42数字里，适配器曾平均略高于专用头；seed1–5复测后专用头平均acc更高（12288：0.6796±0.0079 vs 适配器0.6743/0.6733；49152：0.6986±0.0024 vs 0.6771/0.6777）。适配器仍比纯shared好、drop≈0且省内存，但不能说“平均超过专用头”；详见 `2026-12-20_stage_h_seeds.md`。以下表中适配器行为 seed42单次记录。

## 1. 边界（最高优先级，不可覆盖）

- 全部为内部自包含哈希字符逻辑头；**不用生成式 LLM 参与认知/判断，不调用外部编码器任务头**（阶段H实验没有用任何编码器）。
- 只做**学习空间**（任务头容量/顺序学习/遗忘）；**不扩展对话记忆或其他认知**；P2/记忆文件未动。
- 所有实验只用 **dev 子集观察**（每任务776行）；**冻结test100未参与调参/审计**；每任务训练取3000行（weibo_senti同口径）。
- 任务头都是实验性，**没有注册进 task_service / task_modules**；不冒充服务能力或通用推理。
- 顺序是LCQMC→AFQMC→ChnSentiCorp（3任务），第9轮起加weibo_senti（4任务）；每任务epochs=3、lr=0.08、seed=42。
- 字符哈希逻辑头是无训练框架外的线性模型；训练/推理均为本地CPU可复现。

## 2. 任务

| 任务 | 类型 | 输入 | train/dev（实验） |
|---|---|---|---:|
| LCQMC | 释义匹配二分类 | 句对 | 3000 / 776 |
| AFQMC | 释义匹配二分类 | 句对 | 3000 / 776 |
| ChnSentiCorp | 情感二分类 | 单句 | 3000 / 776 |
| weibo_senti | 情感二分类 | 单句 | 3000 / 776 |

## 3. 三任务核心结果（预算12288 / 49152槽）

> 注：下表适配器/fp16/int8行为 **seed=42 单次**；多种子均值/方差见第13轮文档。不要把单seed数当稳健水平。

| 方法 | 12288槽 平均acc / 最大drop / 总字节 | 49152槽 平均acc / 最大drop / 总字节 | 备注 |
|---|---|---|---|
| 纯shared | 0.631 / 0.091 / 49,156 | 0.680 / 0.057 / 196,612 | 会遗忘；换序可到32.5pt drop |
| 专用头 | 0.687 / 0 / 49,164 | 0.702 / 0 / 196,620 | 不更新旧头，drop=0 |
| 共享+额外回放（ratio0.5 / 0.25） | 0.668 / 0.055 / 295,860 | 0.688 / 0.028 / 320,486 | 额外步数+回放缓冲 |
| 共享+固定预算回放（ratio0.5） | 0.655 / 0.039 / 295,860 | 0.699 / 0.001 / 443,316 | 同27k步；大预算几乎追平专用但内存2.25× |
| 适配器 fp32（k1024） | 0.689 / 0 / 65,548 | 0.698 / 0 / 213,004 | 冻结底座+残差 |
| 适配器 fp16底座+适配器（k1024） | 0.6886 / 0 / **32,780** | 0.6980 / 0 / **106,508** | 中/大预算比专用更省 |
| **适配器 int8底座+适配器（k1024）** | **0.6894 / 0 / 18,456** | **0.6954 / 0 / 55,320** | 容量优先；精度最高差0.7pt |
| 适配器 int8（k4096） | 0.6912 / 0 / 36,888 | 0.6967 / 0 / 73,752 | k更大精度小升、内存升 |

## 4. 四任务链结果（加 weibo_senti）

> 注：下表是seed=42单次记录；seed1–5多种子复核见第13轮文档：12288槽适配器int8 0.7395±0.0068 vs 专用0.7368±0.0110（噪声内基本持平）；49152槽适配器0.7468±0.0096 vs 专用0.7554±0.0043（专用高约0.9点）。四任务适配器同样不能称“平均胜专用”，稳健优势是drop≈0/内存大省。

| 方法 | 12288槽 平均acc / drop / 字节 | 49152槽 平均acc / drop / 字节 |
|---|---|---|
| 纯shared | 0.703 / 0.101 / 49,156 | 0.741 / 0.049 / 196,612 |
| 专用头 | 0.743 / 0 / 49,168 | 0.762 / 0 / 196,624 |
| 适配器 fp32（k1024） | 0.751 / 0 / 61,456 | 0.7635 / 0 / 208,912 |
| 适配器 fp16底座+适配器（k1024） | 0.7506 / 0 / 36,880 | 0.7635 / 0 / 110,608 |
| **适配器 int8底座+适配器（k1024）** | **0.7513 / 0 / 21,536** | **0.7610 / 0.006 / 58,400** |

## 5. 各方法结论（含负结果，不藏）

1. **纯shared确实忘**：3任务最大drop 8–9pt；4任务链10.1pt；换序（情感先）最高32.5pt。容量翻倍可减半但不能消掉。
2. **回放有效但有账要算**：固定27k步时，49152槽ratio0.5平均0.699、最大drop0.001（接近专用0.702/0），但总内存443KB（2.25×专用）；小预算ChnSentiCorp掉点。额外回放步数则会多27k→40.5k步。
3. **朴素权重保护不行**：feature-freeze平均0.49–0.53且drop更差；简化online-L2/EWC λ1/10不赢基线且多花2倍锚点内存；λ100数值不稳定不纳入。
4. **适配器是容量-保持折中，不是平均acc冠军**：冻结底座+top-k残差，drop≈0为架构保证；多种子下平均acc比专用头低0.5–2.1pt；内存显著更省（int8 12288:18.5KB vs49.2KB；49152:55.3KB vs196.6KB）；仍比纯shared高约3.2/0.4pt。
5. **量化几乎免费**：单seed42/fp16 vs fp32差≤0.04pt；多个种子下int8与fp16平均差异在std内（12288:0.6733 vs0.6743；49152:0.6777 vs0.6771）；int8总字节仅专用头的25%–72%。
6. **小/大预算选择不是唯一**：3072槽单seed下int8适配器0.6723/9.2KB优于专用0.6435/12.3KB（未做多种子复核）；49152多种子均值专用0.6986±0.0024/196.6KB > int8适配器0.6777±0.0132/55.3KB（-2.1pt换-72%内存）；seed42的0.6954/0.6980是单次好运。k4096只在部分任务提点，无平均大收益。
7. **多种子方差（seed1–5）**：纯shared drop 8.2±1.6/4.2±0.5pt；适配器drop≈0；但适配器49152方差大（std≈0.013–0.014），seed42是单次好运不是稳定水平。详见 `2026-12-20_stage_h_seeds.md`。
8. **顺序稳健（seed42）**：三顺序平均acc 0.671–0.700，drop≈0（fp32/fp16一致）；但底座偏科会压后学任务约1–2点；多seed未覆盖所有顺序。
9. **底座部分解冻**：小/中预算极小比例（0.01/0.10）只+0.2~0.6pt且重引入≤1.5pt遗忘；大预算冻结最好；ratio0.25普遍变差。部分解冻+回放组合更差（avg0.662–0.694、内存152–460KB）。
10. **未达/不做**：没有把这些实验头接进服务；没有验证更多任务/更复杂架构；没有证明跨客户/跨领域通用；没有改P2或对话记忆。

## 6. 复现命令（全部在项目根运行）

```powershell
.\.venv\Scripts\python.exe tests\test_learning_space.py
.\.venv\Scripts\python.exe tools\stage_h_capacity_forgetting.py
.\.venv\Scripts\python.exe tools\stage_h_replay.py
.\.venv\Scripts\python.exe tools\stage_h_fixed_protection.py --exp fixed
.\.venv\Scripts\python.exe tools\stage_h_fixed_protection.py --exp protect --lambdas 1,10
.\.venv\Scripts\python.exe tools\stage_h_adapters.py
.\.venv\Scripts\python.exe tools\stage_h_order.py
.\.venv\Scripts\python.exe tools\stage_h_partial_base.py
.\.venv\Scripts\python.exe tools\stage_h_partial_replay.py
.\.venv\Scripts\python.exe tools\stage_h_long_chain.py
.\.venv\Scripts\python.exe tools\stage_h_adapter_quant.py
.\.venv\Scripts\python.exe tools\stage_h_base_quant.py
.\.venv\Scripts\python.exe tools\stage_h_long_chain_quant.py
.\.venv\Scripts\python.exe tools\stage_h_order_quant.py
.\.venv\Scripts\python.exe tools\stage_h_int8.py
.\.venv\Scripts\python.exe tools\stage_h_long_chain_int8.py
.\.venv\Scripts\python.exe tools\stage_h_seeds.py
```

结果JSON都在 `data/experiments/`（data不入git，但每篇文档记录数值）。单测 `tests/test_learning_space.py` 当前8/8。

## 7. 下一步（如果妈妈还要继续）

- 继续压缩/低秩共享底座，或测试更多任务/更长链；
- 若要服务化，先为选定适配器头补稳定/版本/回滚 registry 与跨领域检查（当前明确没做）；
- 继续坚持：不把表层/共享隔离的drop=0说成“真不忘”，不把量化/适配器当通用推理。
