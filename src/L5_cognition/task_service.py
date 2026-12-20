"""Unified internal task service: load verified task heads and predict.

Only self-contained internal heads are runnable without a language encoder.
Encoder-dependent heads (OCNLI/CMRC) return an explicit refusal; this service
never calls an external task head or a generative LLM for judgment.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.L5_cognition import task_modules as tm  # noqa: E402
from src.L5_cognition.capability_catalog import get as catalog_get, counts  # noqa: E402

SELF_CONTAINED = {
    "lcqmc": "lcqmc_internal_v1",
    "chnsenticorp": "chnsenticorp_internal_v1",
    "weibo_senti": "weibo_senti_internal_v1",
    "thucnews": "thucnews_internal_v1",
    "csl_keyword_verification": "csl_keyword_internal_v2",
}
DEPENDENT = {"ocnli", "cmrc"}


def health() -> dict:
    mods = {}
    for task, modid in SELF_CONTAINED.items():
        r = tm.load(modid)
        mods[task] = {"module": modid, "ok": r.get("ok", False),
                      "version": r.get("version")}
    cap = tm.capacity()
    return {"ok": all(m["ok"] for m in mods.values()) and cap["remaining_bytes"] >= 0,
            "tasks": mods, "capacity": cap, "catalog": counts()}


def predict(task_id: str, text: str, text2: str | None = None) -> dict:
    t = catalog_get(task_id)
    if t is None:
        return {"ok": False, "reason": "unknown_task"}
    if task_id == "zh_pronoun_rules":
        from src.L5_cognition.zh_rules import pronouns_in
        return {"ok": True, "task": task_id, "pronouns": pronouns_in(text)}
    if task_id == "zh_pinyin_initials_rules":
        from pypinyin import lazy_pinyin
        s = "".join(p[0] for p in lazy_pinyin(str(text)) if p)
        return {"ok": bool(text), "task": task_id, "initials": s}
    if task_id == "zh_pinyin_rules":
        from pypinyin import lazy_pinyin
        return {"ok": bool(text), "task": task_id, "pinyin": lazy_pinyin(str(text))}
    if task_id == "zh_interjection_onomatopoeia_rules":
        from src.L5_cognition.zh_rules import interjection_onomatopoeia
        return {"ok": True, "task": task_id, "categories": interjection_onomatopoeia(text)}
    if task_id == "zh_adjective_rules":
        from src.L5_cognition.zh_rules import adjectives_in
        return {"ok": True, "task": task_id, "adjectives": adjectives_in(text)}
    if task_id == "zh_verb_rules":
        from src.L5_cognition.zh_rules import verbs_in
        return {"ok": True, "task": task_id, "verbs": verbs_in(text)}
    if task_id == "zh_noun_rules":
        from src.L5_cognition.zh_rules import nouns_in
        return {"ok": True, "task": task_id, "nouns": nouns_in(text)}
    if task_id == "zh_adverb_rules":
        from src.L5_cognition.zh_rules import adverbs_in
        return {"ok": True, "task": task_id, "adverbs": adverbs_in(text)}
    if task_id == "zh_structural_particle_rules":
        from src.L5_cognition.zh_rules import structural_particles
        return {"ok": True, "task": task_id, "particles": structural_particles(text)}
    if task_id == "zh_preposition_rules":
        from src.L5_cognition.zh_rules import prepositions
        return {"ok": True, "task": task_id, "prepositions": prepositions(text)}
    if task_id == "zh_causal_template_rules":
        from src.L5_cognition.zh_rules import extract_causal
        return {"ok": True, "task": task_id, "relations": extract_causal(text)}
    if task_id == "zh_part_whole_relation_rules":
        from src.L5_cognition.zh_rules import extract_part_whole
        return {"ok": True, "task": task_id, "relations": extract_part_whole(text)}
    if task_id == "zh_relation_extraction_rules":
        from src.L5_cognition.zh_rules import extract_relations
        return {"ok": True, "task": task_id, "relations": extract_relations(text)}
    if task_id == "zh_person_name_extraction_rules":
        from src.L5_cognition.zh_rules import extract_person_names
        return {"ok": True, "task": task_id, "names": extract_person_names(text)}
    if task_id == "zh_org_place_extraction_rules":
        from src.L5_cognition.zh_rules import extract_org_place
        return {"ok": True, "task": task_id, "entities": extract_org_place(text)}
    if task_id == "zh_contact_extraction_rules":
        from src.L5_cognition.zh_rules import extract_contacts
        return {"ok": True, "task": task_id, "contacts": extract_contacts(text)}
    if task_id == "zh_aspect_marker_rules":
        from src.L5_cognition.zh_rules import aspect_markers
        return {"ok": True, "task": task_id, "aspect": aspect_markers(text)}
    if task_id == "zh_modal_particle_rules":
        from src.L5_cognition.zh_rules import modal_particles
        return {"ok": True, "task": task_id, "particles": modal_particles(text)}
    if task_id == "zh_punctuation_rules":
        from src.L5_cognition.zh_rules import punctuation_names
        return {"ok": True, "task": task_id, "punctuation": punctuation_names(text)}
    if task_id == "zh_text_normalization_rules":
        from src.L5_cognition.zh_rules import normalize_text
        return {"ok": True, "task": task_id, "normalized": normalize_text(text)}
    if task_id == "zh_quantity_extraction_rules":
        from src.L5_cognition.zh_rules import extract_quantities
        return {"ok": True, "task": task_id, "quantities": extract_quantities(text)}
    if task_id == "zh_slot_extraction_rules":
        from src.L5_cognition.zh_rules import extract_slots
        return {"ok": True, "task": task_id, "slots": extract_slots(text)}
    if task_id == "zh_dialogue_intent_rules":
        from src.L5_cognition.zh_rules import dialogue_intent_rule
        r = dialogue_intent_rule(text)
        return {"ok": r is not None, "task": task_id, "intent": r}
    if task_id == "zh_question_type_rules":
        from src.L5_cognition.zh_rules import question_type
        r = question_type(text)
        return {"ok": r is not None, "task": task_id, "question_type": r}
    if task_id == "zh_rhetorical_question_rules":
        from src.L5_cognition.zh_rules import rhetorical_question
        return {"ok": True, "task": task_id, "rhetorical": rhetorical_question(text)}
    if task_id == "zh_sentiment_lexicon_rules":
        from src.L5_cognition.zh_rules import sentiment_lexicon_rule
        s = sentiment_lexicon_rule(text)
        return {"ok": s is not None, "task": task_id, "sentiment": s}
    if task_id == "zh_spatial_marker_rules":
        from src.L5_cognition.zh_rules import spatial_markers
        return {"ok": True, "task": task_id, "markers": spatial_markers(text)}
    if task_id == "zh_simile_marker_rules":
        from src.L5_cognition.zh_rules import simile_marker
        return {"ok": True, "task": task_id, "simile_marker": simile_marker(text)}
    if task_id == "zh_ba_bei_transform_rules":
        from src.L5_cognition.zh_rules import ba_bei_transform
        r = ba_bei_transform(text)
        return {"ok": r is not None, "task": task_id, "transformed": r}
    if task_id == "zh_simple_svo_rules":
        from src.L5_cognition.zh_rules import svo_roles
        r = svo_roles(text)
        return {"ok": r is not None, "task": task_id, "roles": r}
    if task_id == "zh_ba_bei_roles_rules":
        from src.L5_cognition.zh_rules import ba_bei_roles
        r = ba_bei_roles(text)
        return {"ok": r is not None, "task": task_id, "roles": r}
    if task_id == "zh_syntax_marker_rules":
        from src.L5_cognition.zh_rules import syntax_marker
        r = syntax_marker(text)
        return {"ok": r is not None, "task": task_id, "construction": r}
    if task_id == "zh_conjunction_rules":
        from src.L5_cognition.zh_rules import conjunction_groups
        return {"ok": True, "task": task_id, "categories": conjunction_groups(text)}
    if task_id == "zh_discourse_marker_rules":
        from src.L5_cognition.zh_rules import discourse_type
        r = discourse_type(text)
        return {"ok": r is not None, "task": task_id, "relation": r}
    if task_id == "zh_sequence_sort_rules":
        from src.L5_cognition.zh_rules import sort_by_sequence
        parts = [x for x in str(text).split("|") if x.strip()]
        return {"ok": bool(parts), "task": task_id, "ordered": sort_by_sequence(parts)}
    if task_id == "zh_word_segmentation_rules":
        import json as _json
        from src.L5_cognition.zh_rules import MEASURE_WORDS, ANTONYMS, SYNONYMS, max_match_segment
        lex = set(MEASURE_WORDS) | set(ANTONYMS) | set(SYNONYMS) | {"我们", "他们", "喜欢", "读书", "公园", "今天", "天气", "很好"}
        lex |= set(_json.loads((ROOT / "data/eval/clue/chid/idiomDict.json").read_text(encoding="utf-8")).keys())
        return {"ok": bool(text), "task": task_id, "tokens": max_match_segment(text, lex)}
    if task_id == "zh_sentence_split_rules":
        from src.L5_cognition.zh_rules import split_sentences
        return {"ok": True, "task": task_id, "sentences": split_sentences(text)}
    if task_id == "zh_sentence_type_rules":
        from src.L5_cognition.zh_rules import sentence_type
        return {"ok": True, "task": task_id, "sentence_type": sentence_type(text)}
    if task_id == "zh_synonym_rules":
        from src.L5_cognition.zh_rules import synonym
        s = synonym(text)
        return {"ok": s is not None, "task": task_id, "synonym": s}
    if task_id == "zh_antonym_rules":
        from src.L5_cognition.zh_rules import antonym
        a = antonym(text)
        return {"ok": a is not None, "task": task_id, "antonym": a}
    if task_id == "zh_measure_word_rules":
        from src.L5_cognition.zh_rules import measure_word
        m = measure_word(text)
        return {"ok": m is not None, "task": task_id, "measure_word": m}
    if task_id == "zh_reduplication_rules":
        from src.L5_cognition.zh_rules import reduplication_type
        r = reduplication_type(text)
        return {"ok": r is not None, "task": task_id, "pattern": r}
    if task_id == "zh_lexical_duplicate_rules":
        from src.L5_cognition.zh_rules import char_jaccard
        if text2 is None:
            return {"ok": False, "reason": "need_text2_second_text"}
        s = char_jaccard(text, text2)
        return {"ok": True, "task": task_id, "similarity": round(s, 3), "duplicate": s >= 0.8}
    if task_id == "zh_percent_rules":
        from src.L5_cognition.zh_rules import percent_cn
        v = percent_cn(text)
        return {"ok": v is not None, "task": task_id, "value": v}
    if task_id == "zh_discount_rules":
        from src.L5_cognition.zh_rules import discount_cn
        v = discount_cn(text)
        return {"ok": v is not None, "task": task_id, "price": v}
    if task_id == "zh_rmb_uppercase_to_int_rules":
        from src.L5_cognition.zh_rules import rmb_upper_to_int
        n = rmb_upper_to_int(text)
        return {"ok": n is not None, "task": task_id, "amount": n}
    if task_id == "zh_rmb_uppercase_rules":
        from src.L5_cognition.zh_rules import rmb_upper_cn
        try:
            n = int(str(text).replace("元", "").strip())
            return {"ok": 0 <= n <= 9999, "task": task_id, "rmb_upper": rmb_upper_cn(n)}
        except ValueError:
            return {"ok": False, "task": task_id, "reason": "bad_amount"}
    if task_id == "zh_unit_conversion_rules":
        from src.L5_cognition.zh_rules import convert_unit_cn
        v = convert_unit_cn(text)
        return {"ok": v is not None, "task": task_id, "result": v}
    if task_id == "zh_decimal_fraction_rules":
        from src.L5_cognition.zh_rules import decimal_cn, fraction_cn
        v = fraction_cn(text)
        if v is None:
            v = decimal_cn(text)
        return {"ok": v is not None, "task": task_id, "value": v}
    if task_id == "zh_number_sort_rules":
        from src.L5_cognition.zh_rules import sort_cn_numbers
        try:
            out = sort_cn_numbers(text)
            return {"ok": bool(out), "task": task_id, "ordered": out}
        except ValueError:
            return {"ok": False, "task": task_id, "reason": "bad_number"}
    if task_id == "zh_numeric_comparison_rules":
        from src.L5_cognition.zh_rules import compare_numbers_cn
        r = compare_numbers_cn(text)
        return {"ok": r is not None, "task": task_id, "result": r}
    if task_id == "zh_arithmetic_rules":
        from src.L5_cognition.zh_rules import arithmetic_cn
        r = arithmetic_cn(text)
        return {"ok": r is not None, "task": task_id, "result": r}
    if task_id == "zh_event_end_clock_rules":
        from src.L5_cognition.zh_rules import event_end_clock_cn
        v = event_end_clock_cn(text)
        return {"ok": v is not None, "task": task_id, "end_time": v}
    if task_id == "zh_clock_diff_rules":
        from src.L5_cognition.zh_rules import clock_diff_minutes
        if text2 is None:
            return {"ok": False, "reason": "need_text2_end_clock"}
        d = clock_diff_minutes(text, text2)
        return {"ok": d is not None, "task": task_id, "minutes": d}
    if task_id == "zh_clock_rules":
        from src.L5_cognition.zh_rules import clock_cn
        c = clock_cn(text)
        return {"ok": c is not None, "task": task_id, "time": c}
    if task_id == "zh_date_format_rules":
        from src.L5_cognition.zh_rules import normalize_date_any
        d = normalize_date_any(text)
        return {"ok": d is not None, "task": task_id, "date": d}
    if task_id == "zh_weekday_rules":
        from src.L5_cognition.zh_rules import weekday_cn
        w = weekday_cn(text)
        return {"ok": w is not None, "task": task_id, "weekday": w}
    if task_id == "zh_date_add_rules":
        from src.L5_cognition.zh_rules import date_add_days
        if text2 is None:
            return {"ok": False, "reason": "need_text2_days"}
        try:
            d = date_add_days(text, int(text2))
        except ValueError:
            d = None
        return {"ok": d is not None, "task": task_id, "date": d}
    if task_id == "zh_int_to_cn_rules":
        from src.L5_cognition.zh_rules import int_to_cn
        try:
            n = int(str(text).strip())
            return {"ok": 0 <= n <= 9999, "task": task_id, "reading": int_to_cn(n)}
        except ValueError:
            return {"ok": False, "task": task_id, "reason": "bad_number"}
    if task_id == "zh_year_reading_rules":
        from src.L5_cognition.zh_rules import year_cn
        try:
            y = int(str(text).strip())
            return {"ok": y >= 0, "task": task_id, "reading": year_cn(y)}
        except ValueError:
            return {"ok": False, "task": task_id, "reason": "bad_year"}
    if task_id == "zh_date_diff_rules":
        from src.L5_cognition.zh_rules import date_diff_days
        if text2 is None:
            return {"ok": False, "reason": "need_text2_end_date"}
        n = date_diff_days(text, text2)
        return {"ok": n is not None, "task": task_id, "days": n}
    if task_id == "zh_comparative_chain_rules":
        from src.L5_cognition.zh_rules import tallest_from_chain
        r = tallest_from_chain(text)
        return {"ok": r is not None, "task": task_id, "tallest": r}
    if task_id == "zh_response_type_rules":
        from src.L5_cognition.zh_rules import response_type
        r = response_type(text)
        return {"ok": r is not None, "task": task_id, "response": r}
    if task_id == "zh_politeness_marker_rules":
        from src.L5_cognition.zh_rules import politeness_marker
        r = politeness_marker(text)
        return {"ok": r is not None, "task": task_id, "style": r}
    if task_id == "zh_evidential_marker_rules":
        from src.L5_cognition.zh_rules import evidential_marker
        r = evidential_marker(text)
        return {"ok": r is not None, "task": task_id, "source": r}
    if task_id == "zh_deontic_marker_rules":
        from src.L5_cognition.zh_rules import deontic_marker
        r = deontic_marker(text)
        return {"ok": r is not None, "task": task_id, "deontic": r}
    if task_id == "zh_modality_marker_rules":
        from src.L5_cognition.zh_rules import modality_marker
        r = modality_marker(text)
        return {"ok": r is not None, "task": task_id, "modality": r}
    if task_id == "zh_degree_marker_rules":
        from src.L5_cognition.zh_rules import degree_marker
        r = degree_marker(text)
        return {"ok": r is not None, "task": task_id, "degree": r}
    if task_id == "zh_comparative_rules":
        from src.L5_cognition.zh_rules import compare_taller
        r = compare_taller(text)
        return {"ok": r is not None, "task": task_id, "taller": r[0] if r else None,
                "relation": r[1] if r else None}
    if task_id == "zh_relative_time_rules":
        import datetime
        from src.L5_cognition.zh_rules import relative_date
        try:
            base = datetime.date.fromisoformat(text2) if text2 else datetime.date.today()
        except ValueError:
            return {"ok": False, "reason": "bad_base_date"}
        d = relative_date(text, base)
        return {"ok": d is not None, "task": task_id, "base": base.isoformat(), "normalized": d}
    if task_id == "zh_negation_rules":
        from src.L5_cognition.zh_rules import negation_count
        n = negation_count(text)
        return {"ok": n > 0, "task": task_id, "negation_count": n,
                "negated": n > 0, "double_negation": n >= 2}
    if task_id == "zh_number_date_rules":
        from src.L5_cognition.zh_rules import normalize_date, normalize_number
        d = normalize_date(text)
        if d is not None:
            return {"ok": True, "task": task_id, "kind": "date", "normalized": d}
        n = normalize_number(text)
        return {"ok": n is not None, "task": task_id, "kind": "number", "normalized": n}
    if task_id == "idiom_definition_lookup_rules":
        import json
        d = json.loads((ROOT / "data/eval/clue/chid/idiomDict.json").read_text(encoding="utf-8"))
        if text not in d:
            return {"ok": False, "task": task_id, "reason": "not_in_idiom_dict"}
        return {"ok": True, "task": task_id, "idiom": text, "definition": d[text]}
    if task_id == "idiom_structure_rules":
        import json
        d = json.loads((ROOT / "data/eval/clue/chid/idiomDict.json").read_text(encoding="utf-8"))
        if text not in d:
            return {"ok": False, "task": task_id, "reason": "not_in_idiom_dict"}
        return {"ok": True, "task": task_id, "idiom": text, "length": len(text),
                "first": text[0], "last": text[-1]}
    if task_id == "idiom_definition_retrieval":
        from tools.idiom_match import grams
        import json, math
        d = json.loads((ROOT / "data/eval/clue/chid/idiomDict.json").read_text(encoding="utf-8"))
        items = list(d.items())
        df = {}
        for _, desc in items:
            for g in grams(desc): df[g] = df.get(g, 0) + 1
        n = len(items)
        q = grams(text)
        scored = []
        for idiom, desc in items:
            gs = grams(desc)
            val = sum((math.log((n + 1) / (df.get(g, 0) + 1)) + 1) for g in q if g in gs)
            norm = math.sqrt(sum((math.log((n + 1) / (df.get(g, 0) + 1)) + 1) ** 2 for g in gs)) + 1e-9
            scored.append((val / norm, idiom, desc))
        scored.sort(reverse=True)
        return {"ok": True, "task": task_id, "top1_idiom": scored[0][1],
                "top1_definition": scored[0][2], "top5": [x[1] for x in scored[:5]]}
    if task_id == "idiom_chain_phonetic_rules":
        import collections, json
        from pypinyin import lazy_pinyin
        idioms = json.loads((ROOT / "data/eval/clue/chid/idiomDict.json").read_text(encoding="utf-8")).keys()
        by_first = collections.defaultdict(list)
        for w in idioms:
            if w: by_first[lazy_pinyin(w[0])[0]].append(w)
        nxt = by_first.get(lazy_pinyin(text[-1])[0], []) if text else []
        return {"ok": True, "task": task_id, "input": text,
                "next": nxt[0] if nxt else None, "has_next": bool(nxt)}
    if task_id == "idiom_chain":
        import collections, json
        idioms = json.loads((ROOT / "data/eval/clue/chid/idiomDict.json").read_text(encoding="utf-8")).keys()
        by_first = collections.defaultdict(list)
        for w in idioms:
            if w: by_first[w[0]].append(w)
        nxt = by_first.get(text[-1], []) if text else []
        return {"ok": True, "task": task_id, "input": text,
                "next": nxt[0] if nxt else None, "has_next": bool(nxt)}
    if task_id in DEPENDENT:
        return {"ok": False, "reason": "encoder_dependent",
                "detail": "该内部头仍以外部编码器隐藏态为输入；不在本服务偷用编码器/外部任务头"}
    modid = SELF_CONTAINED.get(task_id)
    if not modid:
        return {"ok": False, "reason": "head_not_persisted"}
    mod = tm.load(modid)
    if not mod.get("ok"):
        return {"ok": False, "reason": "module_missing_or_checksum", "module": modid}
    d = pathlib.Path(mod["path"])
    if task_id == "csl_keyword_verification":
        if text2 is None:
            return {"ok": False, "reason": "need_text2_keywords"}
        import joblib
        from scipy.sparse import hstack
        from tools.csl_features import rule_features
        obj = joblib.load(d / "csl_keyword_internal_v2.joblib")
        kw = text2.split("|")
        X = obj["vec"].transform([text + " [SEP] " + text2])
        R = obj["scaler"].transform(rule_features([(text, kw, 0)]))
        label = obj["clf"].predict(hstack([X, R]).tocsr())[0]
        return {"ok": True, "task": task_id, "label": str(label)}
    if task_id == "lcqmc":
        if text2 is None:
            return {"ok": False, "reason": "need_text2"}
        from tools.lcqmc_train import features
        z = np.load(d / "lcqmc_hash_logreg_v1.npz")
        ids = features(text, text2)
        zlogit = float(z["W"][ids].sum() + z["b"])
        label = 1 if zlogit > 0 else 0
        return {"ok": True, "task": task_id, "label": label,
                "confidence": round(abs(1 / (1 + np.exp(-zlogit)) - 0.5) * 2, 3)}
    import joblib
    fn = d / f"{modid}_tfidf_v1.joblib"
    clf = joblib.load(fn)
    label = clf.predict([text])[0]
    return {"ok": True, "task": task_id, "label": str(label)}


def main() -> int:
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--health", action="store_true")
    ap.add_argument("--predict")
    ap.add_argument("--text", default="")
    ap.add_argument("--text2", default=None)
    a = ap.parse_args()
    if a.predict:
        print(json.dumps(predict(a.predict, a.text, a.text2), ensure_ascii=False, indent=2))
        return 0
    if a.health:
        h = health()
        print(json.dumps(h, ensure_ascii=False, indent=2))
        return 0 if h["ok"] else 1
    from src.L5_cognition.capability_catalog import list_tasks
    for t in list_tasks():
        print(f"{t['id']:14s} {t['family']:24s} {t['metric']:28s} {t['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
