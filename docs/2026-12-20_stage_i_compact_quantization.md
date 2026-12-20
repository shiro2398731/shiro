# 阶段I：compact记录量化——别对绝对值fp16，存offset

## 问题

真实live向量绝对值很大（本次522区成员 absmax **52,486**；float16在该量级步长约32），而成员离质心/近邻的差异很小（fp64最近距离中位0.14）。直接float16量化会把微小差异抹平。测试正确压缩方式：mu用float32，成员存**相对mu的offset**再float16；另测fp64/fp32/绝对fp16。

## 方法

真实522个有≥2成员区，每区留1成员查询、其余选2个diverse代表；候选评分=查询到代表成员最小距离；ground truth=查询所属区；d2/d1门控T=1.5/2.0；二进制payload只算mu+2代表成员（float32/16等），不含索引/元数据。只读临时l5，不改活状态。

## 结果

| 存储方案 | Top1 | Top5 | T=2门控覆盖 | T=2精确 | T=2错答 | 二进制payload/条 | 522条二进制payload | base64约 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fp64 | 95.41% | 99.04% | 88.34% | 98.27% | 8 | 3,078 B | 1.61 MB | 2.15 MB |
| fp32 | 95.41% | 99.04% | 88.15% | 98.26% | 8 | 1,539 B | 0.805 MB | 1.07 MB |
| **fp16_offsets**（mu fp32 + 成员offset fp16） | **95.41%** | **99.04%** | **87.95%** | **98.26%** | **8** | **1,024 B** | **0.535 MB** | **0.714 MB** |
| fp16_abs（绝对值的fp16） | 94.46% | 99.04% | **0.19%** | — | 0（几乎不回答） | 768 B | 0.401 MB | 0.535 MB |

- 成员相对mu的offset绝对值最大约 **64.2**，在float16精确可表示范围内；量化后Top1/门控几乎完全不变。
- **绝对fp16失败**：最近距离中位0.14→40.4，d2/d1几乎全是1.0，T=2几乎全部弃答（0.19% coverage）；不能直接用fp16存原始mu/成员。
- 存储对比：当前JSON记录约4.18MB（522条，r2），fp16_offsets二进制payload 0.535MB + base64约0.714MB（另加metadata/索引），约 **6倍缩小**；比fp64 1.61MB小3倍；比全部JSON小很多。
- 这只是存储层；是否值得存members仍取决于多线索消歧价值与成本；但可以确定：*如果存*，用offset fp16是正确的省钱办法；mu要保留float32。

## 候选建议

- 若实现记录器：mu/scale等用float32；代表成员以相对mu的float16 offsets存，并带 `encoding: fp16_offsets`、格式版本；写入/读取反量化到float64/32。
- 需再测：量化对k=4多线索检索的影响（本轮只测单线索）；对更多代表成员/更多区域的泛化；加入索引/元数据后的实际文件大小。
- 不做绝对fp16；当前的JSON float全精度也不是长久之计。

## 复现

```powershell
.\.venv\Scripts\python.exe tools\stage_i_compact_quantization.py
```
结果JSON：`data/experiments/stage_i_compact_quantization_results.json`（不入git）。
