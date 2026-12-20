# 汉语能力清单（2026-12-20 更新）

总数：91；通过：82；未达：9。

说明：规则/词典/表层项不冒充强推理；self_contained=False表示仍需外部编码器隐藏态。

| 任务 | 类别 | 指标 | 目标 | 状态 | 自包含 |
|---|---|---|---|---|---|
| ocnli | NLI | 82/99=82.8% | ≥80,逐类≥60 | pass | False |
| lcqmc | paraphrase | 85/100=85.0% | ≥80 | pass | True |
| cmrc | reading | EM45%,F1 65.2% | F1≥65(尽量) | pass | False |
| chnsenticorp | sentiment | 91/100=91.0% (dev90.9%) | ≥80 | pass | True |
| weibo_senti | sentiment | 99/100=99.0% (dev97.6%) | ≥80 | pass | True |
| thucnews | topic | 100/100=100% (dev100%) | ≥80 | pass | True |
| afqmc | paraphrase | 集成冻结63/100(val64.8%); 单头61 | ≥80 | fail | False |
| wsc | coreference | 62/100=62.0% | ≥70 | fail | False |
| chid | idiom_cloze | 41/100=41.0%内部;语言层40% | ≥70 | fail | False |
| tnews | topic | 54/100=54.0% | ≥65 | fail | True |
| iflytek | app_topic | 55/100=55.0% | ≥65 | fail | True |
| c3 | multiple_choice_reading | 48/100=48.0% | ≥65 | fail | True |
| csl_keyword_verification | keyword_authenticity | v2 TF-IDF+规则冻结71/100(val70.3%);v1 56/100 | ≥70 | pass | True |
| idiom_definition_retrieval | idiom_semantic_retrieval | BM25 top1 45%,top10 64%; 去套话top10 68%; TF-IDF40/65 | top1≥50%,top10≥80% | fail | True |
| idiom_chain | lexical_graph | 可用后继71/71合法;三级链43/100 | 三级链≥60/100 | fail | True |
| zh_number_date_rules | numeric_date_rules | 日期100/100;数字0-99 100/100;否定冒烟8/8 | 日期/数字≥95% | pass | True |
| zh_negation_rules | negation_rules | 100/100 | ≥95% | pass | True |
| zh_relative_time_rules | relative_time_rules | 100/100 | ≥95% | pass | True |
| zh_comparative_rules | comparative_rules | 100/100 | ≥95% | pass | True |
| idiom_structure_rules | lexical_structure_lookup | 100/100(结构访问) | ≥95% | pass | True |
| zh_measure_word_rules | measure_word_lexicon | 100/100(词典覆盖) | ≥95% | pass | True |
| zh_comparative_chain_rules | comparative_chain_rules | 100/100 | ≥95% | pass | True |
| zh_date_diff_rules | date_arithmetic_rules | 100/100 | ≥95% | pass | True |
| zh_arithmetic_rules | arithmetic_rules | 100/100 | ≥95% | pass | True |
| zh_antonym_rules | antonym_lexicon | 100/100(词典覆盖) | ≥95% | pass | True |
| zh_synonym_rules | synonym_lexicon | 100/100(词典覆盖) | ≥95% | pass | True |
| zh_sentence_type_rules | sentence_type_rules | 100/100 | ≥95% | pass | True |
| idiom_chain_phonetic_rules | phonetic_lexical_graph | 可用后继100/100合法;三级链100/100 | ≥95% | pass | True |
| zh_discourse_marker_rules | discourse_markers | 100/100 | ≥95% | pass | True |
| zh_pinyin_rules | pinyin_lookup | 100/100(输出合法性) | ≥95% | pass | True |
| zh_weekday_rules | weekday_lookup | 100/100 | ≥95% | pass | True |
| zh_clock_rules | clock_time_rules | 100/100 | ≥95% | pass | True |
| zh_clock_diff_rules | clock_time_arithmetic | 100/100 | ≥95% | pass | True |
| zh_sentence_split_rules | sentence_segmentation | 100/100 | ≥95% | pass | True |
| zh_numeric_comparison_rules | numeric_comparison | 100/100 | ≥95% | pass | True |
| zh_unit_conversion_rules | unit_conversion_rules | 100/100 | ≥95% | pass | True |
| zh_lexical_duplicate_rules | lexical_similarity | 100/100 | ≥95% | pass | True |
| zh_dialogue_intent_rules | dialogue_intent_surface | 100/100 | ≥95% | pass | True |
| zh_slot_extraction_rules | slot_extraction_rules | 100/100 | ≥95% | pass | True |
| idiom_definition_lookup_rules | idiom_definition_lookup | 100/100(非空释义查表) | ≥95% | pass | True |
| zh_discount_rules | discount_arithmetic | 100/100 | ≥95% | pass | True |
| zh_rmb_uppercase_rules | rmb_format_rules | 100/100(结构)+样例通过 | ≥95% | pass | True |
| zh_rmb_uppercase_to_int_rules | rmb_parse_rules | 100/100 | ≥95% | pass | True |
| zh_reduplication_rules | morphological_reduplication | 100/100 | ≥95% | pass | True |
| zh_decimal_fraction_rules | decimal_fraction_rules | 100/100 | ≥95% | pass | True |
| zh_contact_extraction_rules | contact_extraction_rules | 100/100 | ≥95% | pass | True |
| zh_text_normalization_rules | text_normalization | 100/100 | ≥95% | pass | True |
| zh_percent_rules | percentage_arithmetic | 100/100 | ≥95% | pass | True |
| zh_date_add_rules | date_arithmetic_rules | 100/100 | ≥95% | pass | True |
| zh_event_end_clock_rules | clock_duration_rules | 100/100 | ≥95% | pass | True |
| zh_pinyin_initials_rules | pinyin_initials_lookup | 100/100(输出合法性) | ≥95% | pass | True |
| cmrc_self_contained_rule_reader | reading_extraction_rules | EM=0%,F1=8.4% | F1≥65(原内部span头过,此规则基线未达) | fail | True |
| zh_pronoun_rules | pronoun_lexicon | 100/100(词表命中) | ≥95% | pass | True |
| zh_sequence_sort_rules | discourse_sequence | 100/100 | ≥95% | pass | True |
| zh_year_reading_rules | year_reading_rules | 100/100 | ≥95% | pass | True |
| zh_date_format_rules | date_format_normalization | 100/100 | ≥95% | pass | True |
| zh_punctuation_rules | punctuation_lexicon | 100/100 | ≥95% | pass | True |
| zh_syntax_marker_rules | syntax_marker_surface | 100/100 | ≥95% | pass | True |
| zh_int_to_cn_rules | number_reading_rules | 100/100(往返) | ≥95% | pass | True |
| zh_simile_marker_rules | rhetoric_marker_surface | 100/100 | ≥95% | pass | True |
| zh_rhetorical_question_rules | rhetoric_question_surface | 100/100 | ≥95% | pass | True |
| zh_modal_particle_rules | modal_particle_lexicon | 100/100 | ≥95% | pass | True |
| zh_sentiment_lexicon_rules | sentiment_lexicon | 100/100 | ≥95% | pass | True |
| zh_aspect_marker_rules | aspect_marker_lexicon | 100/100 | ≥95% | pass | True |
| zh_degree_marker_rules | degree_marker_surface | 100/100 | ≥95% | pass | True |
| zh_question_type_rules | question_type_surface | 100/100 | ≥95% | pass | True |
| zh_modality_marker_rules | modality_surface | 100/100 | ≥95% | pass | True |
| zh_deontic_marker_rules | deontic_surface | 100/100 | ≥95% | pass | True |
| zh_evidential_marker_rules | evidential_surface | 100/100 | ≥95% | pass | True |
| zh_ba_bei_roles_rules | surface_role_extraction | 100/100 | ≥95% | pass | True |
| zh_politeness_marker_rules | politeness_surface | 100/100 | ≥95% | pass | True |
| zh_word_segmentation_rules | lexicon_segmentation | 100/100 | ≥95% | pass | True |
| zh_quantity_extraction_rules | quantity_extraction | 100/100 | ≥95% | pass | True |
| zh_ba_bei_transform_rules | syntactic_transformation | 100/100 | ≥95% | pass | True |
| zh_number_sort_rules | number_ordering_rules | 100/100 | ≥95% | pass | True |
| zh_response_type_rules | response_type_surface | 100/100 | ≥95% | pass | True |
| zh_org_place_extraction_rules | entity_extraction_rules | 100/100 | ≥95% | pass | True |
| zh_person_name_extraction_rules | entity_extraction_rules | 100/100 | ≥95% | pass | True |
| zh_spatial_marker_rules | spatial_marker_surface | 100/100 | ≥95% | pass | True |
| zh_preposition_rules | function_word_lexicon | 100/100 | ≥95% | pass | True |
| zh_structural_particle_rules | function_word_lexicon | 100/100 | ≥95% | pass | True |
| zh_conjunction_rules | conjunction_category_lexicon | 100/100 | ≥95% | pass | True |
| zh_adverb_rules | function_word_lexicon | 100/100 | ≥95% | pass | True |
| zh_interjection_onomatopoeia_rules | function_word_lexicon | 100/100 | ≥95% | pass | True |
| zh_simple_svo_rules | surface_role_extraction | 100/100 | ≥95% | pass | True |
| zh_noun_rules | function_word_lexicon | 100/100(词表覆盖) | ≥95% | pass | True |
| zh_verb_rules | function_word_lexicon | 100/100(词表覆盖) | ≥95% | pass | True |
| zh_adjective_rules | function_word_lexicon | 100/100(词表覆盖) | ≥95% | pass | True |
| zh_relation_extraction_rules | relation_extraction_rules | 100/100 | ≥95% | pass | True |
| zh_part_whole_relation_rules | relation_extraction_rules | 100/100 | ≥95% | pass | True |
| zh_causal_template_rules | relation_extraction_rules | 100/100 | ≥95% | pass | True |
