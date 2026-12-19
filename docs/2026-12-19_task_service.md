# 统一内部判定服务与能力清单（阶段D，2026-12-19）

## 能力清单

`src/L5_cognition/capability_catalog.py`：12项任务（6通过6未达），逐项记录数据来源/冻结定义/内部头/是否自包含/指标/目标/状态/复现入口。通过6项：OCNLI、LCQMC、CMRC、ChnSentiCorp、weibo_senti、THUCNews；未达：AFQMC、WSC、CHID、TNEWS、IFLYTEK、C3。

## 自包含任务头（已持久登记）

```text
data/models/tasks/
  lcqmc_internal_v1              字符哈希LogReg权重
  chnsenticorp_internal_v1       TF-IDF+LogReg joblib
  weibo_senti_internal_v1        TF-IDF+LogReg joblib
  thucnews_internal_v1           TF-IDF+LogReg joblib
  ocnli_internal_v1              依赖1.3B编码器隐藏态的MLP（服务拒绝独立推理）
```

- 容量：约21MB / 100MB，余约83.8MB。
- 语言模块：`data/models/language/chid_idiom_v1/v2` 保留两个最好、校验通过。

## 统一服务

`src/L5_cognition/task_service.py`：

- `--list`：输出能力清单；
- `--health`：加载校验4个自包含内部头、容量/余量、catalog统计；
- `--predict <task> --text ... [--text2 ...]`：从任务 registry 加载内部头预测；LCQMC返回0/1，情感/新闻返回标签；
- OCNLI/CMRC：明确返回 `ok=false, reason=encoder_dependent`，不偷用外部编码器/任务头/LLM；
- 不调用生成式LLM、不调用外部任务分类头。

P2健康 `tools/p2_health.py` 已只读接入 `service`，`modules_ok=true`。测试 `tests/test_task_service.py`（自包含预测 + encoder_dependent拒绝）与 `tests/test_capability_catalog.py` 通过。

复现：

```powershell
C:\neolaunchertest\3\bot-3021443116\shiro_alice\.venv\Scripts\python.exe src\L5_cognition\task_service.py --health
C:\neolaunchertest\3\bot-3021443116\shiro_alice\.venv\Scripts\python.exe src\L5_cognition\task_service.py --predict chnsenticorp --text "房间很干净"
```
