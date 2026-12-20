"""Unified internal task service tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.task_service import health, predict  # noqa: E402


def test_service():
    h = health()
    assert h["ok"], h
    r = predict("chnsenticorp", "房间很干净，服务很好")
    assert r["ok"] and r["label"] in ("0", "1")
    r = predict("lcqmc", "怎么办理", "如何办理")
    assert r["ok"] and r["label"] in (0, 1)
    r = predict("ocnli", "苹果是水果", "水果是植物")
    assert not r["ok"] and r["reason"] == "encoder_dependent"
    r = predict("zh_reduplication_rules", "高高兴兴")
    assert r["ok"] and r["pattern"] == "AABB"
    r = predict("zh_lexical_duplicate_rules", "今天天气很好", "今天天气很好")
    assert r["ok"] and r["duplicate"]
    r = predict("zh_rmb_uppercase_to_int_rules", "壹仟贰佰叁拾肆元整")
    assert r["ok"] and r["amount"] == 1234
    r = predict("zh_rmb_uppercase_rules", "1234")
    assert r["ok"] and r["rmb_upper"] == "壹仟贰佰叁拾肆元整"
    r = predict("zh_percent_rules", "一百的百分之二十是多少")
    assert r["ok"] and r["value"] == 20.0
    r = predict("zh_discount_rules", "原价一百元打八折")
    assert r["ok"] and r["price"] == 80.0
    r = predict("zh_decimal_fraction_rules", "三分之二")
    assert r["ok"] and abs(r["value"] - 2/3) < 1e-9
    r = predict("zh_unit_conversion_rules", "三米等于多少厘米")
    assert r["ok"] and r["result"] == 300
    r = predict("zh_number_sort_rules", "十二、三、五")
    assert r["ok"] and r["ordered"] == ["三", "五", "十二"]
    r = predict("zh_numeric_comparison_rules", "三和五哪个大")
    assert r["ok"] and r["result"][0] == "second"
    r = predict("zh_arithmetic_rules", "三加五等于几")
    assert r["ok"] and r["result"] == 8
    r = predict("zh_event_end_clock_rules", "下午三点开始，持续两小时")
    assert r["ok"] and r["end_time"] == "17:00"
    r = predict("zh_clock_diff_rules", "下午三点", "下午五点半")
    assert r["ok"] and r["minutes"] == 150
    r = predict("zh_clock_rules", "下午三点半")
    assert r["ok"] and r["time"] == "15:30"
    r = predict("zh_int_to_cn_rules", "1234")
    assert r["ok"] and r["reading"] == "一千二百三十四"
    r = predict("zh_year_reading_rules", "2026")
    assert r["ok"] and r["reading"] == "二〇二六"
    r = predict("zh_date_add_rules", "2026-12-20", "10")
    assert r["ok"] and r["date"] == "2026-12-30"
    r = predict("zh_date_format_rules", "2026年12月20日")
    assert r["ok"] and r["date"] == "2026-12-20"
    r = predict("zh_weekday_rules", "2026-12-20")
    assert r["ok"] and r["weekday"] == "日"
    r = predict("zh_date_diff_rules", "2024-02-27", "2024-03-01")
    assert r["ok"] and r["days"] == 3
    r = predict("zh_comparative_chain_rules", "小明比小红高，小红比小刚高，谁最高？")
    assert r["ok"] and r["tallest"] == "小明"
    r = predict("zh_pronoun_rules", "他们是谁")
    assert r["ok"] and "他们" in r["pronouns"]["personal"] and "谁" in r["pronouns"]["interrogative"]
    r = predict("zh_pinyin_initials_rules", "名不虚传")
    assert r["ok"] and r["initials"] == "mbxc"
    r = predict("zh_pinyin_rules", "名不虚传")
    assert r["ok"] and len(r["pinyin"]) == 4
    r = predict("zh_aspect_marker_rules", "我去过北京。")
    assert r["ok"] and r["aspect"] == ["guo"]
    r = predict("zh_modal_particle_rules", "你去吗？")
    assert r["ok"] and r["particles"] == ["吗"]
    r = predict("zh_punctuation_rules", "你好，世界！")
    assert r["ok"] and r["punctuation"] == ["逗号", "感叹号"]
    r = predict("zh_text_normalization_rules", "　ＡＢＣ　１２３　")
    assert r["ok"] and r["normalized"] == "ABC 123"
    r = predict("zh_interjection_onomatopoeia_rules", "雨哗哗地下。")
    assert r["ok"] and r["categories"] == ["onomatopoeia"]
    r = predict("zh_adjective_rules", "这个很漂亮。")
    assert r["ok"] and "漂亮" in r["adjectives"]
    r = predict("zh_verb_rules", "他喜欢读书。")
    assert r["ok"] and "喜欢" in r["verbs"]
    r = predict("zh_noun_rules", "这里有老师。")
    assert r["ok"] and "老师" in r["nouns"]
    r = predict("zh_adverb_rules", "他已经来了。")
    assert r["ok"] and r["adverbs"] == ["已经"]
    r = predict("zh_structural_particle_rules", "跑得很快")
    assert r["ok"] and r["particles"] == ["得"]
    r = predict("zh_preposition_rules", "关于这个问题，我们在会上讨论。")
    assert r["ok"] and "关于" in r["prepositions"] and "在" in r["prepositions"] and "于" not in r["prepositions"]
    r = predict("zh_causal_template_rules", "因为下雨，所以没出门。")
    assert r["ok"] and r["relations"][0]["cause"] == "下雨"
    r = predict("zh_part_whole_relation_rules", "车轮是汽车的一部分。")
    assert r["ok"] and r["relations"][0]["part"] == "车轮"
    r = predict("zh_relation_extraction_rules", "小明是小红的老师。")
    assert r["ok"] and r["relations"][0]["relation"] == "老师"
    r = predict("zh_person_name_extraction_rules", "他叫张三。")
    assert r["ok"] and r["names"] == ["张三"]
    r = predict("zh_org_place_extraction_rules", "我在北京大学工作。")
    assert r["ok"] and r["entities"]["orgs"] == ["北京大学"]
    r = predict("zh_contact_extraction_rules", "邮箱user1@example.com，手机13800000001。")
    assert r["ok"] and r["contacts"]["emails"] == ["user1@example.com"] and r["contacts"]["phones"] == ["13800000001"]
    r = predict("zh_quantity_extraction_rules", "这里有三个苹果和两本书。")
    assert r["ok"] and "三个" in r["quantities"] and "两本" in r["quantities"]
    r = predict("zh_slot_extraction_rules", "2026-12-20，价格35元，上涨12%。")
    assert r["ok"] and r["slots"]["dates"] == ["2026-12-20"] and r["slots"]["amounts"] == ["35元"]
    r = predict("zh_dialogue_intent_rules", "谢谢你帮我")
    assert r["ok"] and r["intent"] == "thanks"
    r = predict("zh_sentiment_lexicon_rules", "这个产品很好")
    assert r["ok"] and r["sentiment"] == "positive"
    assert predict("zh_sentiment_lexicon_rules", "这个产品不好")["sentiment"] == "negative"
    assert predict("zh_sentiment_lexicon_rules", "服务不差")["sentiment"] == "positive"
    r = predict("zh_question_type_rules", "你什么时候出发？")
    assert r["ok"] and r["question_type"] == "time"
    r = predict("zh_rhetorical_question_rules", "难道你不知道吗？")
    assert r["ok"] and r["rhetorical"] is True
    r = predict("zh_spatial_marker_rules", "猫在盒子里面。")
    assert r["ok"] and r["markers"] == ["里面"]
    r = predict("zh_simile_marker_rules", "月亮好像一个大玉盘。")
    assert r["ok"] and r["simile_marker"] is True
    r = predict("zh_ba_bei_transform_rules", "小明把书放在桌上。")
    assert r["ok"] and r["transformed"] == "书被小明放在桌上"
    r = predict("zh_simple_svo_rules", "我吃苹果")
    assert r["ok"] and r["roles"] == {"subject": "我", "verb": "吃", "object": "苹果"}
    r = predict("zh_ba_bei_roles_rules", "小明把书放在桌上。")
    assert r["ok"] and r["roles"]["agent"] == "小明" and r["roles"]["patient"] == "书"
    r = predict("zh_syntax_marker_rules", "我把书放在桌上。")
    assert r["ok"] and r["construction"] == "ba_construction"
    r = predict("zh_conjunction_rules", "如果下雨就不去。")
    assert r["ok"] and r["categories"] == ["conditional"]
    r = predict("zh_discourse_marker_rules", "因为下雨，所以他没来。")
    assert r["ok"] and r["relation"] == "cause"
    r = predict("zh_sequence_sort_rules", "最后总结|首先计划|然后执行")
    assert r["ok"] and r["ordered"] == ["首先计划", "然后执行", "最后总结"]
    r = predict("zh_word_segmentation_rules", "我们喜欢读书")
    assert r["ok"] and r["tokens"] == ["我们", "喜欢", "读书"]
    r = predict("zh_sentence_split_rules", "今天天气很好。我们去公园玩。")
    assert r["ok"] and len(r["sentences"]) == 2
    r = predict("zh_sentence_type_rules", "你今天去吗？")
    assert r["ok"] and r["sentence_type"] == "question"
    r = predict("zh_synonym_rules", "高兴")
    assert r["ok"] and r["synonym"] == "开心"
    r = predict("zh_antonym_rules", "大")
    assert r["ok"] and r["antonym"] == "小"
    r = predict("zh_measure_word_rules", "书")
    assert r["ok"] and r["measure_word"] == "本"
    r = predict("zh_response_type_rules", "不行，我不同意。")
    assert r["ok"] and r["response"] == "refuse"
    r = predict("zh_politeness_marker_rules", "请帮我一下。")
    assert r["ok"] and r["style"] == "polite"
    r = predict("zh_evidential_marker_rules", "据说这里很漂亮。")
    assert r["ok"] and r["source"] == "hearsay"
    r = predict("zh_deontic_marker_rules", "这里禁止吸烟。")
    assert r["ok"] and r["deontic"] == "prohibition"
    r = predict("zh_modality_marker_rules", "他一定会来。")
    assert r["ok"] and r["modality"] == "high"
    r = predict("zh_degree_marker_rules", "他最高。")
    assert r["ok"] and r["degree"] == "superlative"
    r = predict("zh_comparative_rules", "小明比小红高")
    assert r["ok"] and r["taller"] == "小明"
    r = predict("zh_relative_time_rules", "下周一", "2026-12-20")
    assert r["ok"] and r["normalized"] == "2026-12-21"
    r = predict("zh_relative_time_rules", "三天后", "2026-12-20")
    assert r["ok"] and r["normalized"] == "2026-12-23"
    r = predict("zh_negation_rules", "他不得不来")
    assert r["ok"] and r["negation_count"] == 2 and r["double_negation"]
    r = predict("zh_number_date_rules", "二〇二六年十二月二十日")
    assert r["ok"] and r["normalized"] == "2026-12-20"
    r = predict("idiom_definition_retrieval", "名不虚传")
    assert r["ok"] and r["top1_definition"]
    r = predict("idiom_chain", "名不虚传")
    assert r["ok"] and (r["has_next"] is True) and r["next"]
    r = predict("idiom_definition_lookup_rules", "名不虚传")
    assert r["ok"] and "名声" in r["definition"]
    r = predict("idiom_chain_phonetic_rules", "名不虚传")
    assert r["ok"] and r["has_next"] and r["next"]
    r = predict("idiom_structure_rules", "名不虚传")
    assert r["ok"] and r["first"] == "名" and r["last"] == "传" and r["length"] == 4
    r = predict("csl_keyword_verification", "本文研究水声学与FFT波束形成算法", "水声学|FFT|波束形成")
    assert r["ok"] and r["label"] in ("0", "1")
    print("       task service self-contained predict + idiom + encoder-dependent refusal")


if __name__ == "__main__":
    test_service()
    print("\n1/1 passed")
