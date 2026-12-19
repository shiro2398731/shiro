"""Unified task capability catalog for the being's current coverage.

This is a registry/manifest view, not a claim that every task passes. Encoder-
dependent heads are marked honestly. Business decisions still come from the
internal task head; this module never calls an external LLM/task head.
"""
from __future__ import annotations

CATALOG = [
    {"id": "ocnli", "family": "NLI", "dataset": "OCNLI", "frozen": "dev前100(有效99)",
     "source": "CLUEbenchmark/OCNLI", "head": "MLP512 on 1.3B encoder hidden",
     "self_contained": False, "metric": "82/99=82.8%", "target": "≥80,逐类≥60",
     "status": "pass", "repro": "tools/ocnli_internal_1b.py; tools/ocnli_internal_report.py"},
    {"id": "lcqmc", "family": "paraphrase", "dataset": "LCQMC", "frozen": "test前100",
     "source": "github.com/nonva/lcqmc_data", "head": "hashed char logistic",
     "self_contained": True, "metric": "85/100=85.0%", "target": "≥80",
     "status": "pass", "repro": "tools/lcqmc_train.py"},
    {"id": "cmrc", "family": "reading", "dataset": "CMRC2018", "frozen": "dev前100问",
     "source": "CLUE cmrc2018_public.zip", "head": "span reader on QA encoder hidden",
     "self_contained": False, "metric": "EM45%,F1 65.2%", "target": "F1≥65(尽量)",
     "status": "pass", "repro": "tools/cmrc_reader_qa4.py"},
    {"id": "chnsenticorp", "family": "sentiment", "dataset": "ChnSentiCorp_htl_all",
     "frozen": "固定seed切分前100", "source": "github.com/SophonPlus/ChineseNlpCorpus",
     "head": "char TF-IDF+LogReg", "self_contained": True,
     "metric": "91/100=91.0% (dev90.9%)", "target": "≥80", "status": "pass",
     "repro": "tools/sentiment_train.py"},
    {"id": "weibo_senti", "family": "sentiment", "dataset": "weibo_senti_100k",
     "frozen": "固定seed切分前100", "source": "HF dirtycomputer/weibo_senti_100k",
     "head": "char TF-IDF+LogReg", "self_contained": True,
     "metric": "99/100=99.0% (dev97.6%)", "target": "≥80", "status": "pass",
     "repro": "tools/sentiment_weibo.py"},
    {"id": "thucnews", "family": "topic", "dataset": "THUCNews cnews.train子集5343行",
     "frozen": "固定seed前100", "source": "HF dirtycomputer/THUCNews (train子集)",
     "head": "char TF-IDF+LogReg", "self_contained": True,
     "metric": "100/100=100% (dev100%)", "target": "≥80", "status": "pass",
     "repro": "tools/news_train.py"},
    {"id": "afqmc", "family": "paraphrase", "dataset": "AFQMC", "frozen": "dev前100",
     "source": "CLUE afqmc_public.zip", "head": "char hash logistic / QA hidden",
     "self_contained": False, "metric": "58/100=58.0%", "target": "≥80",
     "status": "fail", "repro": "tools/afqmc_train.py; tools/afqmc_qa.py"},
    {"id": "wsc", "family": "coreference", "dataset": "WSC", "frozen": "dev前100",
     "source": "CLUE wsc_public.zip", "head": "span-token MLP on NLI encoder",
     "self_contained": False, "metric": "62/100=62.0%", "target": "≥70",
     "status": "fail", "repro": "tools/wsc_span_tokens.py"},
    {"id": "chid", "family": "idiom_cloze", "dataset": "CHID", "frozen": "dev前100空",
     "source": "CLUE chid_public.zip", "head": "idiom MLM features + internal LogReg",
     "self_contained": False, "metric": "41/100=41.0%内部;语言层40%", "target": "≥70",
     "status": "fail", "repro": "tools/chid_mlm_rank_v2.py"},
    {"id": "tnews", "family": "topic", "dataset": "TNEWS", "frozen": "dev前100",
     "source": "CLUE tnews_public.zip", "head": "char TF-IDF logistic",
     "self_contained": True, "metric": "54/100=54.0%", "target": "≥65",
     "status": "fail", "repro": "tools/clue_classify_tune.py"},
    {"id": "iflytek", "family": "app_topic", "dataset": "IFLYTEK", "frozen": "dev前100",
     "source": "CLUE iflytek_public.zip", "head": "char TF-IDF logistic",
     "self_contained": True, "metric": "55/100=55.0%", "target": "≥65",
     "status": "fail", "repro": "tools/clue_classify_tune.py"},
    {"id": "c3", "family": "multiple_choice_reading", "dataset": "C3",
     "frozen": "d-dev前100问", "source": "CLUE c3_public.zip",
     "head": "lexical overlap / QA encoder hidden / TF-IDF",
     "self_contained": True, "metric": "48/100=48.0%", "target": "≥65",
     "status": "fail", "repro": "tools/c3_baseline.py; tools/c3_encoder.py"},
    {"id": "csl_keyword_verification", "family": "keyword_authenticity", "dataset": "CSL",
     "frozen": "dev前100", "source": "CLUE csl_public.zip", "head": "char TF-IDF+LogReg / overlap rule",
     "self_contained": True, "metric": "v2 TF-IDF+规则冻结71/100(val70.3%);v1 56/100", "target": "≥70",
     "status": "pass", "repro": "tools/csl_features.py; tools/register_csl_v2.py"},
    {"id": "idiom_definition_retrieval", "family": "idiom_semantic_retrieval", "dataset": "idiomDict",
     "frozen": "前100成语", "source": "CHID idiomDict (3848条)", "head": "internal char/2gram IDF overlap retrieval",
     "self_contained": True, "metric": "top1 36%,top10 62%", "target": "top1≥50%,top10≥80%",
     "status": "fail", "repro": "tools/idiom_match.py"},
    {"id": "idiom_chain", "family": "lexical_graph", "dataset": "idiomDict",
     "frozen": "前100起始成语", "source": "CHID idiomDict", "head": "尾字→首字词法图规则",
     "self_contained": True, "metric": "可用后继71/71合法;三级链43/100", "target": "三级链≥60/100",
     "status": "fail", "repro": "tools/idiom_chain.py"},
    {"id": "zh_number_date_rules", "family": "numeric_date_rules", "dataset": "rule frozen100 (synthetic)",
     "frozen": "100日期/0-99数字", "source": "内部规则", "head": "中文数字/日期规范化+否定词检测",
     "self_contained": True, "metric": "日期100/100;数字0-99 100/100;否定冒烟8/8", "target": "日期/数字≥95%",
     "status": "pass", "repro": "tools/numeric_coverage.py"},
    {"id": "zh_negation_rules", "family": "negation_rules", "dataset": "rule frozen100 (synthetic)",
     "frozen": "100否定/双重否定句", "source": "内部规则", "head": "否定词计数/双重否定奇偶",
     "self_contained": True, "metric": "100/100", "target": "≥95%",
     "status": "pass", "repro": "tools/negation_coverage.py"},
    {"id": "zh_relative_time_rules", "family": "relative_time_rules", "dataset": "rule frozen100 (synthetic)",
     "frozen": "100个基准日+相对时间", "source": "内部规则", "head": "相对日期规则运算",
     "self_contained": True, "metric": "100/100", "target": "≥95%",
     "status": "pass", "repro": "tools/time_coverage.py"},
    {"id": "zh_comparative_rules", "family": "comparative_rules", "dataset": "rule frozen100 (synthetic)",
     "frozen": "100比较句", "source": "内部规则", "head": "比较句式规则（比/不如/没有/一样）",
     "self_contained": True, "metric": "100/100", "target": "≥95%",
     "status": "pass", "repro": "tools/compare_coverage.py"},
    {"id": "idiom_structure_rules", "family": "lexical_structure_lookup", "dataset": "idiomDict",
     "frozen": "前100成语", "source": "CHID idiomDict", "head": "首字/末字/字数查表",
     "self_contained": True, "metric": "100/100(结构访问)", "target": "≥95%",
     "status": "pass", "repro": "tools/idiom_structure_coverage.py"},
    {"id": "zh_measure_word_rules", "family": "measure_word_lexicon", "dataset": "rule frozen100 lexicon",
     "frozen": "100个常见名词", "source": "内部词表", "head": "名词→量词查表",
     "self_contained": True, "metric": "100/100(词典覆盖)", "target": "≥95%",
     "status": "pass", "repro": "tools/measure_coverage.py"},
    {"id": "zh_comparative_chain_rules", "family": "comparative_chain_rules", "dataset": "rule frozen100 (synthetic)",
     "frozen": "100条2–3步比较链", "source": "内部规则", "head": "比较句抽取+传递闭包",
     "self_contained": True, "metric": "100/100", "target": "≥95%",
     "status": "pass", "repro": "tools/compare_chain_coverage.py"},
    {"id": "zh_date_diff_rules", "family": "date_arithmetic_rules", "dataset": "rule frozen100 (synthetic)",
     "frozen": "100对ISO日期", "source": "内部规则", "head": "日期差运算",
     "self_contained": True, "metric": "100/100", "target": "≥95%",
     "status": "pass", "repro": "tools/date_diff_coverage.py"},
    {"id": "zh_arithmetic_rules", "family": "arithmetic_rules", "dataset": "rule frozen100 (synthetic)",
     "frozen": "100道中文数字四则", "source": "内部规则", "head": "中文数字解析+加减乘除",
     "self_contained": True, "metric": "100/100", "target": "≥95%",
     "status": "pass", "repro": "tools/arithmetic_coverage.py"},
]


def get(task_id: str):
    for t in CATALOG:
        if t["id"] == task_id:
            return t
    return None


def list_tasks():
    return list(CATALOG)


def counts():
    return {"total": len(CATALOG),
            "pass": sum(1 for t in CATALOG if t["status"] == "pass"),
            "fail": sum(1 for t in CATALOG if t["status"] == "fail")}
