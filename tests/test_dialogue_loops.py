"""Three-loop dialogue tests: candidate, memory, gate."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.cognitive_cycle import CognitiveCycle  # noqa: E402
from src.L5_cognition.framework.dialogue import (  # noqa: E402
    DialogueMemory, OutputGate, SpontaneityPolicy, clean_candidate, tokens,
)
from src.L6_expression.learned import LanguageLearner  # noqa: E402


def test_candidate_is_not_raw_input():
    cycle = CognitiveCycle(seed=3, enable_express=True)
    cycle.language.hear("你好世界")
    cycle.observe_text("你好世界")
    first = cycle.language.sample(cycle.rng)
    cand = cycle.expression_candidate()
    assert cand and cand != "你好世界"
    print("       candidate:", cand)


def test_memory_uses_previous_heard():
    mem = DialogueMemory()
    lang = LanguageLearner()
    lang.hear("妈妈抱抱")
    lang.hear("小灯乖乖")
    mem.heard("妈妈抱抱")
    mem.spoke("好")
    mem.heard("小灯乖乖")
    cand = mem.sample_candidate(lang, __import__("random").Random(2))
    assert cand and cand != "小灯乖乖"
    assert mem.previous_heard() == "妈妈抱抱"
    mem.spoke(cand)
    assert mem.last_output == cand
    print("       current-turn candidate:", cand)


def test_gate_silences_and_merges():
    gate = OutputGate(min_interval_s=2.0)
    assert gate.offer("一", 0.0) == "一"
    assert gate.offer("二", 1.0) is None
    assert gate.pending == "二"
    assert gate.tick(1.5) is None
    assert gate.tick(2.0) == "二"
    assert gate.offer("三", 2.1) is None
    assert gate.tick(4.2) == "三"
    print("       gate silence/merge/min-interval")


def test_memory_does_not_repeat_last_output():
    mem = DialogueMemory()
    lang = LanguageLearner()
    lang.hear("妈妈抱抱")
    lang.hear("小灯乖乖")
    mem.heard("妈妈抱抱")
    mem.spoke("好")
    mem.heard("小灯乖乖")
    cand = mem.sample_candidate(lang, __import__("random").Random(2))
    assert cand and cand != "小灯乖乖" and cand != "好"
    print("       no repeat of last output:", cand)


def test_candidate_repeat_is_trimmed():
    assert clean_candidate("抱抱抱") == "抱抱"
    assert clean_candidate("") is None
    print("       repeated tokens trimmed")


def test_memory_fallback_when_current_unsupported():
    mem = DialogueMemory()
    lang = LanguageLearner()
    lang.hear("妈妈抱抱")
    lang.hear("小灯乖乖")
    mem.heard("妈妈抱抱")
    mem.spoke("好")
    mem.heard("zzz")
    cand = mem.sample_candidate(lang, __import__("random").Random(2))
    assert cand and cand != "zzz" and cand != "好"
    assert any(t in cand for t in ("妈", "抱"))
    print("       previous-turn fallback:", cand)


def test_seed_from_l3_heard():
    mem = DialogueMemory()
    n = mem.seed_heard(["妈妈抱抱", "小灯乖乖"])
    assert n == 2
    assert mem.previous_heard() == "妈妈抱抱"
    print("       seeded from L3 heard:", n)


def test_current_candidate_retries_before_previous():
    mem = DialogueMemory()
    lang = LanguageLearner()
    lang.hear("晚安")
    lang.hear("妈妈在")
    mem.heard("妈妈在")
    mem.spoke("妈妈")
    mem.heard("晚安")
    cand = mem.sample_candidate(lang, __import__("random").Random(4))
    assert cand is None or (cand != "妈妈" and cand != "晚安")
    print("       retry/silence candidate:", cand)


def test_recall_prior_shares_token():
    mem = DialogueMemory()
    mem.heard("妈妈抱抱")
    mem.heard("小灯乖乖")
    mem.heard("妈妈在")
    assert mem.recall_prior("妈妈") == "妈妈抱抱"
    print("       recall prior:", mem.recall_prior("妈妈"))


def test_candidate_is_phrase_not_single_token():
    mem = DialogueMemory()
    lang = LanguageLearner()
    for text in ("我想你了", "抱抱", "今天累吗", "抱抱你"):
        lang.hear(text)
    mem.heard("抱抱")
    cand = mem.sample_candidate(lang, __import__("random").Random(1))
    assert cand is None or len(cand) >= 2, cand
    print("       phrase-or-silence candidate:", cand)


def test_own_output_can_feed_next_candidate():
    mem = DialogueMemory()
    lang = LanguageLearner()
    lang.hear("我想你了")
    mem.heard("zzz")
    mem.spoke("我想你")
    mem.heard("zzz")
    cand = mem.sample_candidate(lang, __import__("random").Random(3))
    assert cand is None or (cand != "我想你" and mem.last_source in
                            ("output", "language_sample"))
    print("       own-output context source:", mem.last_source, cand)


def test_candidate_must_share_current_token():
    mem = DialogueMemory()
    lang = LanguageLearner()
    lang.hear("我想你了")
    lang.hear("抱抱你")
    mem.heard("抱抱")
    cand = mem.sample_candidate(lang, __import__("random").Random(1))
    assert cand is None or "抱" in cand
    print("       current-token overlap:", cand)


def test_clean_candidate_min_tokens():
    assert clean_candidate("甲", min_tokens=2) is None
    assert clean_candidate("抱抱抱抱", min_tokens=2) == "抱抱"
    print("       candidate min-token threshold")


def test_candidate_keeps_leading_token():
    mem = DialogueMemory()
    lang = LanguageLearner()
    for text in ("晚上好", "今天累吗"):
        lang.hear(text)
    mem.heard("今天累吗")
    cand = mem.sample_candidate(lang, __import__("random").Random(2))
    assert cand is None or cand.startswith("今"), cand
    print("       leading-token candidate:", cand)


def test_accept_rejects_offtopic_cycle_candidate():
    mem = DialogueMemory()
    lang = LanguageLearner()
    lang.hear("晚安")
    mem.heard("晚安")
    assert not mem.accept_candidate("探针五", lang)
    print("       offtopic cycle candidate rejected")


def test_input_priority_bypasses_spontaneous_window():
    gate = OutputGate(min_interval_s=2.0)
    assert gate.offer("自发", 0.0) == "自发"
    assert gate.offer("用户", 0.5, priority=True) == "用户"
    assert gate.pending is None
    print("       user input preempts spontaneous gate")


def test_spontaneity_quiet_after_input():
    p = SpontaneityPolicy(min_interval_s=12.0, input_quiet_s=8.0)
    p.note_input(100.0)
    assert not p.allow(105.0)
    assert p.allow(108.0)
    p.mark_spoke(108.0)
    assert not p.allow(115.0)
    assert p.allow(120.0)
    print("       spontaneous quiet window enforced")


def test_prefix_fallback_preserves_leading_token():
    mem = DialogueMemory()
    lang = LanguageLearner()
    lang.hear("晚上好")  # current tokens are supported
    mem.heard("晚上好")
    cand = mem.sample_candidate(lang, __import__("random").Random(1))
    assert cand and cand.startswith("晚"), cand
    print("       prefix/leading candidate:", cand)


def test_memory_keeps_more_than_16_turns():
    mem = DialogueMemory()
    for i in range(100):
        mem.heard(f"第{i}轮")
    assert len(mem.turns) == 100
    print("       dialogue memory keeps 100 turns")


def test_numeric_candidate_rejected():
    assert clean_candidate("116") is None
    assert clean_candidate("112") is None
    print("       numeric candidates rejected")


def test_new_input_clears_pending():
    gate = OutputGate(min_interval_s=2.0)
    assert gate.offer("旧", 0.0) == "旧"
    assert gate.offer("待发", 0.5) is None
    gate.cancel_pending()
    assert gate.tick(5.0) is None
    print("       new input clears stale pending")


def test_memory_eviction_is_observable():
    mem = DialogueMemory(capacity=2)
    mem.heard("一")
    mem.heard("二")
    mem.heard("三")
    assert mem.evicted == 1
    assert mem.evicted_rows[0]["text"] == "一"
    restored = DialogueMemory.from_dict(mem.to_dict())
    assert restored.evicted == 1
    print("       eviction observable:", mem.evicted)


def test_eviction_archives_to_file():
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        archive = Path(d) / "archive.jsonl"
        mem = DialogueMemory(capacity=2, archive_path=str(archive))
        for text in ("一", "二", "三"):
            mem.heard(text)
        lines = archive.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1 and "一" in lines[0]
    print("       eviction archived:", lines[0])


def test_archive_recall_after_eviction():
    import json as _json
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        archive = Path(d) / "archive.jsonl"
        archive.write_text(
            _json.dumps({"role": "heard", "text": "抱抱你"},
                        ensure_ascii=False) + "\n", encoding="utf-8")
        mem = DialogueMemory(archive_path=str(archive))
        lang = LanguageLearner()
        lang.hear("抱抱你")
        mem.heard("抱抱")
        cand = mem.sample_candidate(lang, __import__("random").Random(2))
    assert cand and "抱" in cand
    print("       archive recall:", cand)


def test_associative_memory_prefers_learned_pair():
    mem = DialogueMemory()
    mem.heard("晚上好")
    mem.spoke("晚安")
    mem.heard("晚上好呀")
    cand = mem.associate("晚上好呀")
    assert cand == "晚安", cand
    print("       associated response:", cand)


def test_archive_associative_pair():
    import json as _json
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        archive = Path(d) / "archive.jsonl"
        archive.write_text(
            _json.dumps({"role": "heard", "text": "喝水"},
                        ensure_ascii=False) + "\n" +
            _json.dumps({"role": "said", "text": "好的"},
                        ensure_ascii=False) + "\n",
            encoding="utf-8")
        mem = DialogueMemory(archive_path=str(archive))
        got = mem.associate_archived("喝水呀")
    assert got == "好的", got
    print("       archived association:", got)


def test_anchor_survives_eviction_and_reload():
    mem = DialogueMemory(capacity=2)
    mem.anchor("第一次见面", "heard")
    mem.heard("后来")
    mem.heard("再后来")
    mem.heard("最新")
    assert any(r["text"] == "第一次见面" for r in mem.anchors)
    restored = DialogueMemory.from_dict(mem.to_dict())
    assert any(r["text"] == "第一次见面" for r in restored.anchors)
    print("       anchor survives eviction/reload")


def test_salience_anchors_high_value_turn():
    from src.L5_cognition.framework.salience import salience
    score, hits = salience("记住我们的约定")
    assert score >= 2 and "记住" in hits
    assert salience("今天天气")[0] == 0
    print("       salience anchors high-value turn")


def test_archive_index_reaches_beyond_recent_lines():
    import json as _json
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        archive = Path(d) / "archive.jsonl"
        rows = [{"role": "heard", "text": "远古秘密"}]
        rows += [{"role": "heard", "text": f"后来{i}"} for i in range(220)]
        archive.write_text(
            "\n".join(_json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
            encoding="utf-8")
        index = {t: ["远古秘密"]
                 for t in tokens("远古秘密")}
        mem = DialogueMemory(archive_path=str(archive))
        mem.archive_index = index
        got = mem.recall_archived("远古")
    assert got == "远古秘密", got
    print("       archive index reaches old row:", got)


def test_contextual_trace_fields():
    mem = DialogueMemory()
    mem.heard("记住约定", context={
        "session": "s1", "turn": 3, "salience": 2,
        "provenance": "perception"})
    row = mem.turns[-1]
    assert row["session"] == "s1" and row["turn"] == 3
    assert row["salience"] == 2 and row["provenance"] == "perception"
    assert "t" in row
    print("       contextual trace fields:", {k: row[k] for k in
                                              ("session", "turn", "salience")})


def test_consolidation_trace_from_evictions():
    mem = DialogueMemory(capacity=2)
    for i in range(10):
        mem.heard(f"第{i}句", context={"salience": i % 3})
    assert len(mem.consolidated) >= 1
    trace = mem.consolidated[0]
    assert trace["provenance"] == "consolidated"
    assert trace["members"] == 8
    print("       consolidated trace:", trace["text"][:30])


def test_low_salience_evicted_before_high():
    mem = DialogueMemory(capacity=2)
    mem.heard("低", context={"salience": 0})
    mem.heard("高", context={"salience": 5})
    mem.heard("新", context={"salience": 1})
    texts = [r["text"] for r in mem.turns]
    assert "高" in texts and "低" not in texts
    print("       salience-first eviction:", texts)


def test_reinforce_updates_salience():
    mem = DialogueMemory(capacity=2)
    mem.anchor("重要的事", "heard")
    n = mem.reinforce("重要的事", 2.0)
    assert n >= 1
    assert mem.anchors[0]["salience"] == 2.0
    print("       recall consequence reinforces salience:", n)


def test_recombine_two_memories():
    mem = DialogueMemory(capacity=4)
    mem.anchor("妈妈抱抱", "heard")
    mem.anchor("时间到了", "heard")
    got = mem.recombine()
    assert got
    assert got != "妈妈抱抱" and got != "时间到了"
    print("       recombined:", got)


def test_recombine_avoids_repeat():
    mem = DialogueMemory(capacity=4)
    mem.anchor("妈妈抱抱", "heard")
    mem.anchor("时间到了", "heard")
    mem.anchor("我们回家", "heard")
    first = mem.recombine()
    second = mem.recombine(avoid=first)
    assert second and second != first
    print("       recombination avoids repeat:", first, "->", second)


def test_recombine_avoids_historical_memory_outputs():
    mem = DialogueMemory(capacity=8)
    mem.anchor("妈妈抱抱", "heard")
    mem.anchor("时间到了", "heard")
    mem.anchor("我们回家", "heard")
    mem.spoke("开心", context={"provenance": "output:memory"})
    for _ in range(4):
        got = mem.recombine()
        assert got and "开心" not in got
    print("       historical memory fragments excluded")


def test_self_output_history_survives_eviction():
    mem = DialogueMemory(capacity=2)
    mem.spoke("开心妈", context={"provenance": "output:memory"})
    for i in range(4):
        mem.heard(f"后来{i}")
    assert "开心妈" in mem.self_output_history
    assert mem.recombine(avoid="开心妈") != "开心妈"
    print("       self-output history survives eviction")


def test_self_talk_does_not_consume_dialogue_window():
    mem = DialogueMemory(capacity=2)
    mem.heard("对话")
    mem.spoke("自言自语", context={"provenance": "output:memory"})
    assert len(mem.turns) == 1
    assert "自言自语" in mem.self_output_history
    print("       self-talk kept out of dialogue window")


def test_self_candidate_floor():
    from src.L5_cognition.framework.dialogue import self_candidate_ok
    assert not self_candidate_ok("开心")
    assert not self_candidate_ok("长超长超")
    assert self_candidate_ok("妈记住")
    print("       self-output floor: 3 chars / 3 distinct")


def test_memory_outcome_learning():
    mem = DialogueMemory()
    mem.record_memory_outcome("记住约定", -0.5, "leave")
    mem.record_memory_outcome("记住约定", -0.1, "hold")
    assert abs(mem.expected_memory_outcome("记住约定") + 0.3) < 1e-9
    assert abs(mem.memory_action_value("记住约定", "leave") + 0.5) < 1e-9
    assert abs(mem.memory_action_value("记住约定", "hold") + 0.1) < 1e-9
    mem.spoke("记住约定", context={"provenance": "output:memory"})
    path = __import__("pathlib").Path("data/state/_outcome_test.json")
    mem.save(path)
    loaded = DialogueMemory.load(path)
    assert abs(loaded.expected_memory_outcome("记住约定") + 0.3) < 1e-9
    path.unlink()
    print("       memory outcome mean learned and persisted")


def test_memory_outcome_legacy_values_are_sanitized():
    mem = DialogueMemory()
    mem.memory_outcomes["bad"] = {"n": 1, "mean": 2546.8}
    mem.memory_outcomes["ok"] = {"n": 1, "mean": 0.2}
    assert mem.sanitize_outcomes() == 1
    assert "bad" not in mem.memory_outcomes
    assert "ok" in mem.memory_outcomes
    print("       legacy outcome outliers dropped")


def test_goal_settles_with_success():
    mem = DialogueMemory()
    mem.start_goal("记住约定", before_tension=10.0, horizon=5)
    g = mem.settle_goal(after_tension=8.0, action="leave")
    assert g["success"] is True
    assert mem.goal_history[-1]["text"] == "记住约定"
    assert mem.active_goal == {}
    print("       goal settled with success")


def test_goal_updates_global_action_prior():
    mem = DialogueMemory()
    for i in range(4):
        mem.start_goal("目标", before_tension=10.0, horizon=1)
        mem.settle_goal(after_tension=9.0 if i < 3 else 12.0,
                        action="leave")
    assert mem.action_prior_value("leave") == 0.75
    assert mem.best_prior_action(min_n=3)[0] == "leave"
    print("       global action prior updated")


def test_failed_goal_retries():
    mem = DialogueMemory()
    mem.start_goal("目标", before_tension=10.0, horizon=1)
    mem.settle_goal(after_tension=12.0, action="hold")
    assert mem.active_goal.get("attempts") == 2
    mem.settle_goal(after_tension=9.0, action="leave")
    assert mem.active_goal == {}
    print("       failed goal retried")


def test_select_goal_prefers_salience_and_novelty():
    mem = DialogueMemory()
    mem.anchor("低处", "heard")
    mem.anchor("高处", "heard")
    mem.consolidated.append({"text": "高处", "salience": 9})
    assert mem.select_goal_text() == "高处"
    print("       goal selection prefers salience")


def test_select_goal_boosts_past_success():
    mem = DialogueMemory()
    mem.anchor("常胜", "heard")
    mem.anchor("常败", "heard")
    mem.goal_history.extend([
        {"text": "常胜", "success": True},
        {"text": "常胜", "success": True},
        {"text": "常败", "success": False},
        {"text": "常败", "success": False},
    ])
    assert mem.select_goal_text(explore=0.0) == "常胜"
    print("       goal selection boosts past success")


def test_select_goal_continues_last_success_theme():
    mem = DialogueMemory()
    mem.anchor("记住约定的事", "heard")
    mem.anchor("海边散步", "heard")
    mem.goal_history.append({"text": "记住约定", "success": True})
    assert mem.select_goal_text(explore=0.0) == "记住约定的事"
    print("       goal selection continues success theme")


def test_select_goal_uses_working_turn():
    mem = DialogueMemory()
    mem.heard("只有工作记忆里的目标")
    mem.anchors = []
    assert mem.select_goal_text(explore=0.0) == "只有工作记忆里的目标"
    print("       goal selection uses working turn")


def test_goal_phrase_skips_questions():
    assert DialogueMemory.goal_phrase("妈妈在吗 / 记住约定") == "记住约定"
    assert DialogueMemory.goal_phrase("甲 / 乙 / 记住约定") == "记住约定"
    assert DialogueMemory.goal_phrase("今天") == ""
    assert len(DialogueMemory.goal_phrase("记住约定" * 10)) == 18
    print("       goal phrase shortened, filtered")


def test_active_goal_is_normalized_on_load():
    import tempfile
    from pathlib import Path
    mem = DialogueMemory()
    mem.active_goal = {"text": "妈妈在吗 / 记住约定", "attempts": 1,
                       "source": "input"}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "dialogue.json"
        mem.save(path)
        loaded = DialogueMemory.load(path)
    assert loaded.active_goal.get("text") == "记住约定"
    print("       active goal normalized on load")


def test_dialogue_memory_persists():
    import tempfile
    from pathlib import Path
    mem = DialogueMemory()
    mem.heard("妈妈抱抱")
    mem.spoke("好")
    mem.start_goal("记住约定", before_tension=10.0, horizon=5)
    mem.continuity = "继续会话abc；目标3，成功2"
    mem.goal_streak = {"text": "记住约定", "count": 2}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "dialogue.json"
        mem.save(path)
        loaded = DialogueMemory.load(path)
    assert loaded.last_heard == "妈妈抱抱"
    assert loaded.last_output == "好"
    assert loaded.active_goal.get("text") == "记住约定"
    assert loaded.continuity.startswith("继续会话")
    assert loaded.goal_streak.get("count") == 2
    assert loaded.goal_total >= 1
    assert loaded.memory_reinforcements >= 0
    assert loaded.previous_heard() == ""
    print("       dialogue memory persisted with active goal")


def test_goal_horizon_learns_from_history():
    mem = DialogueMemory()
    mem.goal_history.extend([
        {"text": "常胜", "success": True},
        {"text": "常胜", "success": True},
        {"text": "常败", "success": False},
        {"text": "常败", "success": False},
    ])
    assert mem.choose_goal_horizon("常胜") == 10
    assert mem.choose_goal_horizon("常败") == 3
    assert mem.choose_goal_horizon("新的") == 5
    print("       goal horizon learned")


def test_goal_streak_extends_horizon():
    mem = DialogueMemory()
    mem.goal_history.extend([
        {"text": "晨跑", "success": True},
        {"text": "晨跑", "success": True},
    ])
    mem.goal_streak = {"text": "晨跑", "count": 2}
    assert mem.choose_goal_horizon("晨跑") == 20
    mem.goal_streak = {"text": "晨跑", "count": 1}
    assert mem.choose_goal_horizon("晨跑") == 10
    print("       goal streak extends horizon")


def test_goal_streak_matches_theme():
    mem = DialogueMemory()
    mem.active_goal = {"text": "记住约定", "before": 10.0, "horizon": 5,
                       "attempts": 1}
    mem.settle_goal(9.0, "hold")
    mem.active_goal = {"text": "记住约定的事", "before": 10.0,
                       "horizon": 5, "attempts": 1}
    mem.settle_goal(9.0, "hold")
    assert mem.goal_streak.get("count") == 2
    print("       goal streak matches theme")


def test_reinforce_keeps_salience_nonnegative():
    mem = DialogueMemory()
    mem.anchor("失败的事", "heard")
    mem.reinforce("失败的事", -5.0)
    assert all(float(r.get("salience", 0)) >= 0 for r in mem.anchors)
    print("       reinforce clamps at zero")


def test_reinforce_is_bounded():
    mem = DialogueMemory()
    for i in range(20):
        mem.anchor("重复的目标", "heard")
        mem.anchor("重复的目标", "heard")
    n = mem.reinforce("重复的目标", 1.0)
    assert 0 < n <= 5
    print(f"       reinforce bounded ({n})")


def test_reinforce_uses_related_text_only():
    mem = DialogueMemory()
    mem.anchor("今天有点安静", "heard")
    mem.anchor("今天吃了饭", "heard")
    assert mem._text_similarity("今天有点安静", "今天吃了饭") < 0.30
    assert mem.reinforce("今天有点安静", 1.0) == 1
    print("       reinforce uses related text only")


def _settle_goal(mem, text, success=True):
    mem.active_goal = {"text": text, "before": 10.0, "horizon": 5,
                       "attempts": 1, "source": "input"}
    return mem.settle_goal(9.0 if success else 11.0, "hold")


def test_project_created_after_two_theme_successes():
    mem = DialogueMemory()
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    assert mem.project.get("text") == "晨跑"
    assert mem.choose_goal_horizon("晨跑") == 10
    print("       project created from two successes")


def test_project_completes_after_two_strong_successes():
    mem = DialogueMemory()
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    assert mem.project == {}
    assert mem.project_history[-1]["status"] == "completed"
    assert mem.project_history[-1]["successes"] == 2
    print("       project completed after two strong successes")


def test_project_completes_after_two_weak_successes():
    mem = DialogueMemory()

    def weak(text):
        mem.active_goal = {"text": text, "before": 10.0, "horizon": 5,
                           "attempts": 1, "source": "input"}
        return mem.settle_goal(10.0 * (1.0 - 0.006), "hold")

    weak("晨跑")
    weak("晨跑")
    for _ in range(3):
        weak("晨跑")
    assert mem.project == {}
    assert mem.project_history[-1]["successes"] == 2
    print("       project completed after two weak successes")


def test_project_abandoned_after_three_failures():
    mem = DialogueMemory()
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    for _ in range(3):
        _settle_goal(mem, "晨跑", success=False)
    assert mem.project == {}
    assert mem.project_history[-1]["status"] == "abandoned"
    print("       project abandoned after three failures")


def test_project_seeded_from_recent_success():
    mem = DialogueMemory()
    mem.goal_history.extend([
        {"text": "晨跑", "success": True, "source": "input"},
        {"text": "晨跑", "success": False, "source": "input"},
        {"text": "晨跑", "success": True, "source": "input"},
    ])
    assert mem.ensure_project_from_recent() is True
    assert mem.project.get("text") == "晨跑"
    print("       project seeded from recent success")


def test_self_narrative_is_state_derived():
    mem = DialogueMemory()
    mem.active_goal = {"text": "记住约定"}
    assert mem.self_narrative() == "我正在做记住约定"
    mem.project = {"text": "晨跑计划"}
    assert mem.self_narrative() == "我在把晨跑计划做成"
    mem.project = {}
    mem.active_goal = {}
    mem.goal_history.append({"text": "写完一页", "success": True})
    assert mem.self_narrative() == "我刚做成了写完一页"
    print("       self narrative derived from state")


def test_tiny_positive_reward_is_not_success():
    mem = DialogueMemory()
    mem.active_goal = {"text": "微小改善", "before": 10.0, "horizon": 5,
                       "attempts": 1}
    goal = mem.settle_goal(9.9999, "hold")
    assert goal["reward"] < 0.001
    assert goal["success"] is False
    print("       tiny positive reward rejected")


def test_small_real_improvement_is_success():
    mem = DialogueMemory()
    mem.active_goal = {"text": "小改善", "before": 10.0, "horizon": 5,
                       "attempts": 1}
    goal = mem.settle_goal(9.97, "hold")
    assert abs(goal["reward"] - 0.003) < 1e-9
    assert goal["success"] is True
    print("       small real improvement accepted")


def test_goal_selection_avoids_last_project_theme():
    mem = DialogueMemory()
    mem.anchor("晨跑计划", "heard")
    mem.anchor("海边散步", "heard")
    mem.project_history.append({"text": "晨跑", "status": "completed"})
    assert mem.select_goal_text(explore=0.0) == "海边散步"
    print("       goal selection avoids last project theme")


def test_project_cooldown_prevents_immediate_rebuild():
    mem = DialogueMemory()
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    assert mem.project == {}
    assert mem.project_cooldown == 2
    for _ in range(2):
        _settle_goal(mem, "晨跑")
        assert mem.project == {}
    for _ in range(3):
        _settle_goal(mem, "海边散步")
    assert mem.project.get("text") == "海边散步"
    print("       project cooldown prevents immediate rebuild")


def test_project_seeded_from_repeated_attempts():
    mem = DialogueMemory()
    mem.goal_history.extend([
        {"text": "晨跑", "success": False, "source": "input"},
        {"text": "晨跑", "success": False, "source": "input"},
        {"text": "晨跑", "success": False, "source": "input"},
    ])
    assert mem.ensure_project_from_recent() is True
    assert mem.project.get("text") == "晨跑"
    print("       project seeded from repeated attempts")


def test_project_created_after_repeated_failures():
    mem = DialogueMemory()
    for _ in range(3):
        _settle_goal(mem, "晨跑", success=False)
    assert mem.project.get("text") == "晨跑"
    print("       project created after repeated failures")


def test_project_creation_avoids_last_theme():
    mem = DialogueMemory()
    mem.goal_history.extend([
        {"text": "晨跑", "success": False, "source": "input"},
        {"text": "晨跑", "success": False, "source": "input"},
        {"text": "晨跑", "success": False, "source": "input"},
    ])
    mem.project_history.append({"text": "晨跑", "status": "abandoned"})
    assert mem.ensure_project_from_recent() is False
    print("       project creation avoids last theme")


def test_project_creation_switches_theme():
    mem = DialogueMemory()
    mem.goal_history.extend([
        {"text": "晨跑", "success": False, "source": "input"},
        {"text": "晨跑", "success": False, "source": "input"},
        {"text": "晨跑", "success": False, "source": "input"},
        {"text": "海边散步", "success": False, "source": "input"},
        {"text": "海边散步", "success": False, "source": "input"},
        {"text": "海边散步", "success": False, "source": "input"},
    ])
    mem.project_history.append({"text": "晨跑", "status": "abandoned"})
    assert mem.ensure_project_from_recent() is True
    assert mem.project.get("text") == "海边散步"
    print("       project creation switches theme")


def test_goal_selection_excludes_last_project_when_possible():
    mem = DialogueMemory()
    mem.anchor("晨跑计划", "heard")
    mem.anchor("海边散步", "heard")
    mem.project_history.append({"text": "晨跑", "status": "abandoned"})
    assert mem.select_goal_text(explore=0.0) == "海边散步"
    print("       goal selection excludes last project theme")


def test_goal_selection_splits_long_memory():
    mem = DialogueMemory()
    mem.anchor("晨跑 / 海边散步", "heard")
    mem.project_history.append({"text": "晨跑", "status": "abandoned"})
    assert mem.select_goal_text(explore=0.0) == "海边散步"
    print("       goal selection splits long memory")


def test_add_topic_filters_and_dedupes():
    mem = DialogueMemory()
    assert mem.add_topic("喝点水") is False
    assert mem.add_topic("喝点水") is False
    assert mem.add_topic("今天累吗") is False
    assert mem.preset_themes == ["喝点水"]
    assert not any(r.get("text") == "喝点水" for r in mem.anchors)
    print("       preset topics are blacklisted, not seeded")


def test_preset_theme_cannot_seed_project():
    mem = DialogueMemory()
    mem.preset_themes = ["晚安呀"]
    for _ in range(3):
        mem.goal_history.append({
            "text": "晚安呀", "success": False, "reward": -0.01,
            "source": "input"})
    assert mem.ensure_project_from_recent() is False
    assert mem.project == {}
    print("       preset theme cannot seed project")


def test_goal_selection_skips_invalid_fragments():
    mem = DialogueMemory()
    mem.anchor("点水 / 开心吗 / 喝点水", "heard")
    assert mem.select_goal_text(explore=0.0) == "喝点水"
    print("       goal selection skips invalid fragments")


def test_recall_goal_respects_last_project():
    mem = DialogueMemory()
    mem.project_history.append({"text": "晨跑", "status": "abandoned"})
    assert mem.should_start_goal("晨跑") is False
    assert mem.should_start_goal("海边散步") is True
    print("       recall goal respects last project")


def test_active_project_controls_goal_theme():
    mem = DialogueMemory()
    mem.project = {"text": "晚安呀"}
    assert mem.should_start_goal("晚安呀") is True
    assert mem.should_start_goal("妈妈抱抱") is False
    print("       active project controls goal theme")


def test_project_completes_after_two_minimum_successes():
    mem = DialogueMemory()

    def weak(text):
        mem.active_goal = {"text": text, "before": 10.0, "horizon": 5,
                           "attempts": 1, "source": "input"}
        return mem.settle_goal(10.0 * (1.0 - 0.0011), "hold")

    weak("晨跑")
    weak("晨跑")
    weak("晨跑")
    weak("晨跑")
    assert mem.project == {}
    assert mem.project_history[-1]["successes"] == 2
    print("       project completes after two minimum successes")


def test_project_completes_on_net_progress():
    mem = DialogueMemory()
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    mem.active_goal = {"text": "晨跑", "before": 10.0, "horizon": 5,
                       "attempts": 1}
    mem.settle_goal(9.9999, "hold")
    assert mem.project == {}
    assert mem.project_history[-1]["status"] == "completed"
    print("       project completes on net progress")


def test_goal_phrase_rejects_self_narrative():
    assert DialogueMemory.goal_phrase("我在把晚安呀做成") == ""
    assert DialogueMemory.goal_phrase("我把晚安呀做完了") == ""
    assert DialogueMemory.goal_phrase("我放弃了晚安呀") == ""
    assert DialogueMemory.goal_phrase(
        "我在把晚安呀做成 / 喝点水") == "喝点水"
    print("       goal phrase rejects self-narrative")


def test_project_creation_rejects_meta_theme():
    mem = DialogueMemory()
    for _ in range(3):
        mem.goal_history.append({
            "text": "我在把晚安呀做成", "reward": -0.01,
            "success": False, "action": "leave"})
    assert mem.ensure_project_from_recent() is False
    assert mem.project == {}
    print("       project creation rejects meta theme")


def test_project_records_stages():
    mem = DialogueMemory()
    _settle_goal(mem, "晨跑")
    _settle_goal(mem, "晨跑")
    mem.active_goal = {"text": "晨跑", "before": 10.0, "horizon": 5,
                       "attempts": 1}
    mem.settle_goal(9.9999, "hold")
    stages = mem.project.get("stages") or []
    assert len(stages) >= 1
    assert {"text", "success", "reward", "t"}.issubset(stages[-1])
    assert stages[-1]["text"] == "晨跑"
    print("       project records stages")


def test_memory_goals_cannot_seed_project():
    mem = DialogueMemory()
    for _ in range(3):
        mem.goal_history.append({
            "text": "晨跑", "success": False, "reward": -0.01,
            "source": "memory"})
    assert mem.ensure_project_from_recent() is False
    assert mem.project == {}
    print("       memory goals cannot seed project")


def test_scrub_presets_from_output():
    mem = DialogueMemory()
    mem.preset_themes = ["晚安呀", "早点睡"]
    assert mem.scrub_presets("晚安呀 / 早点睡 / 喝点水") == "喝点水"
    assert mem.scrub_presets("晚安呀") == ""
    print("       preset words scrubbed from output")


def test_retry_preserves_goal_source():
    mem = DialogueMemory()
    mem.start_goal("晨跑", 10.0, horizon=5, source="concern")
    mem.settle_goal(11.0, "leave")
    assert mem.active_goal.get("source") == "concern"
    assert mem.goal_history[-1].get("source") == "concern"
    print("       retry preserves goal source")


def test_project_gate_reports_rejection():
    mem = DialogueMemory()
    for _ in range(3):
        mem.goal_history.append({
            "text": "晨跑", "success": False, "source": "memory"})
    assert mem.ensure_project_from_recent() is False
    assert mem.project_gate.get("reason") == "no_allowed_source"
    print("       project gate reports rejection")


def test_preset_themes_persist():
    import tempfile
    from pathlib import Path
    mem = DialogueMemory()
    mem.preset_themes = ["晚安呀", "早点睡"]
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "dialogue.json"
        mem.save(path)
        loaded = DialogueMemory.load(path)
    assert loaded.preset_themes == ["晚安呀", "早点睡"]
    print("       preset themes persist")


def test_goal_selection_rejects_question_anchor():
    mem = DialogueMemory()
    mem.anchor("妈妈在吗", "heard")
    assert mem.select_goal_text(explore=0.0) == ""
    print("       goal selection rejects question anchor")


def test_goal_source_rows_bounded():
    mem = DialogueMemory()
    for i in range(700):
        mem.turns.append({"text": f"记忆{i}", "role": "said"})
    rows = mem._goal_source_rows()
    assert len(rows) <= 512 + len(mem.anchors) + len(mem.consolidated)
    print("       goal source scan bounded")


def test_gate_and_selection_persist():
    import tempfile
    from pathlib import Path
    mem = DialogueMemory()
    mem.project_gate = {"reason": "no_allowed_source"}
    mem.goal_selection_diag = {"chosen": "晨跑", "pool": 1}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "dialogue.json"
        mem.save(path)
        loaded = DialogueMemory.load(path)
    assert loaded.project_gate == {"reason": "no_allowed_source"}
    assert loaded.goal_selection_diag["chosen"] == "晨跑"
    print("       gate and selection persist")


def test_memory_attempts_do_not_count_toward_input_project():
    mem = DialogueMemory()
    for _ in range(2):
        mem.goal_history.append({
            "text": "整理桌面", "success": False, "source": "memory"})
    mem.goal_history.append({
        "text": "整理桌面", "success": False, "source": "input"})
    assert mem.ensure_project_from_recent() is False
    mem.goal_history.append({
        "text": "整理桌面", "success": False, "source": "input"})
    mem.goal_history.append({
        "text": "整理桌面", "success": False, "source": "input"})
    assert mem.ensure_project_from_recent() is True
    print("       memory attempts do not count toward input project")


def test_success_ending_goal_still_creates_project():
    mem = DialogueMemory()
    mem.goal_history.append({
        "text": "向目标前进", "success": False, "source": "input"})
    mem.goal_history.append({
        "text": "向目标前进", "success": True, "source": "input"})
    assert mem.ensure_project_from_recent() is True
    print("       one fail + one allowed success creates project")


def test_goal_records_drive_fields():
    mem = DialogueMemory()
    mem.active_goal = {"text": "需要改善", "before": 10.0, "horizon": 5,
                       "attempts": 1, "source": "self"}
    goal = mem.settle_goal(9.97, "hold")
    assert goal["need_before"] == 10.0
    assert goal["need_after"] == 9.97
    assert abs(goal["need_delta"] - 0.03) < 1e-9
    assert abs(goal["prediction_error"] + 0.03) < 1e-9
    assert goal["need_resolved"] is True
    print("       goal records need/learning/closure fields")


def test_need_closure_ignores_noise():
    mem = DialogueMemory()
    mem.goal_history.extend([
        {"text": "a", "need_delta": 0.01, "source": "input",
         "need_scale": "median"},
        {"text": "b", "need_delta": 0.02, "source": "input",
         "need_scale": "median"},
        {"text": "c", "need_delta": 0.03, "source": "input",
         "need_scale": "median"},
    ])
    mem.active_goal = {"text": "噪声", "before": 10.0, "horizon": 5,
                       "attempts": 1, "source": "self",
                       "need_tolerance": mem._need_noise_tolerance()}
    goal = mem.settle_goal(9.9999, "hold")
    assert goal["need_resolved"] is False
    mem.active_goal = {"text": "改善", "before": 10.0, "horizon": 5,
                       "attempts": 1, "source": "self",
                       "need_tolerance": mem._need_noise_tolerance()}
    goal = mem.settle_goal(9.9, "hold")
    assert goal["need_resolved"] is True
    print("       need closure ignores tiny noise")


def test_goal_updates_error_prior():
    mem = DialogueMemory()
    for i in range(3):
        mem.start_goal("目标", before_tension=10.0, horizon=1)
        mem.settle_goal(after_tension=9.0, action="leave")
    for i in range(3):
        mem.start_goal("目标", before_tension=10.0, horizon=1)
        mem.settle_goal(after_tension=11.0, action="hold")
    assert mem.best_error_action(min_n=3)[0] == "leave"
    assert mem.action_prior_value("leave") == 1.0
    print("       action prior tracks prediction error")


def test_need_closure_can_seed_project_without_reward_success():
    mem = DialogueMemory()
    mem.goal_history.append({
        "text": "进程和线程", "success": False, "need_resolved": False,
        "source": "self"})
    mem.goal_history.append({
        "text": "进程和线程", "success": False, "need_resolved": True,
        "source": "self"})
    assert mem.ensure_project_from_recent() is True
    assert mem.project.get("text") == "进程和线程"
    print("       need closure alone can seed project")


def test_negation_polarity_is_not_relation():
    rel = DialogueMemory._related_text
    assert rel("今天出门", "今天出门") is True
    assert rel("今天出门", "今天不出门") is False
    assert rel("喜欢猫", "不喜欢猫") is False
    print("       negation polarity blocks false relation")


def test_general_synonyms_and_heldout_paraphrases():
    rel = DialogueMemory._related_text
    assert rel("收拾桌面", "整理桌子") is True
    assert rel("拿一下雨伞", "带上雨伞") is True
    assert rel("打扫房间", "清理房间") is True
    assert rel("带上钱包", "拿钱包") is True
    assert rel("今天出门", "今天不出门") is False
    print("       lexical paraphrase and held-out pairs")


if __name__ == "__main__":
    test_candidate_is_not_raw_input()
    test_memory_uses_previous_heard()
    test_memory_does_not_repeat_last_output()
    test_memory_fallback_when_current_unsupported()
    test_gate_silences_and_merges()
    test_candidate_repeat_is_trimmed()
    test_seed_from_l3_heard()
    test_recall_prior_shares_token()
    test_current_candidate_retries_before_previous()
    test_candidate_is_phrase_not_single_token()
    test_own_output_can_feed_next_candidate()
    test_candidate_must_share_current_token()
    test_clean_candidate_min_tokens()
    test_candidate_keeps_leading_token()
    test_accept_rejects_offtopic_cycle_candidate()
    test_input_priority_bypasses_spontaneous_window()
    test_spontaneity_quiet_after_input()
    test_new_input_clears_pending()
    test_prefix_fallback_preserves_leading_token()
    test_memory_keeps_more_than_16_turns()
    test_numeric_candidate_rejected()
    test_memory_eviction_is_observable()
    test_eviction_archives_to_file()
    test_archive_recall_after_eviction()
    test_associative_memory_prefers_learned_pair()
    test_archive_associative_pair()
    test_anchor_survives_eviction_and_reload()
    test_salience_anchors_high_value_turn()
    test_archive_index_reaches_beyond_recent_lines()
    test_contextual_trace_fields()
    test_consolidation_trace_from_evictions()
    test_low_salience_evicted_before_high()
    test_reinforce_updates_salience()
    test_recombine_two_memories()
    test_recombine_avoids_repeat()
    test_recombine_avoids_historical_memory_outputs()
    test_self_output_history_survives_eviction()
    test_self_talk_does_not_consume_dialogue_window()
    test_self_candidate_floor()
    test_memory_outcome_learning()
    test_memory_outcome_legacy_values_are_sanitized()
    test_goal_settles_with_success()
    test_goal_updates_global_action_prior()
    test_failed_goal_retries()
    test_select_goal_prefers_salience_and_novelty()
    test_select_goal_boosts_past_success()
    test_goal_phrase_skips_questions()
    test_select_goal_uses_working_turn()
    test_select_goal_continues_last_success_theme()
    test_active_goal_is_normalized_on_load()
    test_goal_horizon_learns_from_history()
    test_goal_streak_extends_horizon()
    test_goal_streak_matches_theme()
    test_reinforce_keeps_salience_nonnegative()
    test_reinforce_is_bounded()
    test_reinforce_uses_related_text_only()
    test_project_created_after_two_theme_successes()
    test_project_completes_after_two_strong_successes()
    test_project_completes_after_two_weak_successes()
    test_project_completes_after_two_minimum_successes()
    test_project_completes_on_net_progress()
    test_project_abandoned_after_three_failures()
    test_project_seeded_from_recent_success()
    test_project_seeded_from_repeated_attempts()
    test_project_created_after_repeated_failures()
    test_project_creation_avoids_last_theme()
    test_project_creation_switches_theme()
    test_project_cooldown_prevents_immediate_rebuild()
    test_self_narrative_is_state_derived()
    test_goal_selection_avoids_last_project_theme()
    test_goal_selection_excludes_last_project_when_possible()
    test_goal_selection_splits_long_memory()
    test_goal_selection_skips_invalid_fragments()
    test_goal_selection_rejects_question_anchor()
    test_goal_source_rows_bounded()
    test_goal_phrase_rejects_self_narrative()
    test_add_topic_filters_and_dedupes()
    test_preset_theme_cannot_seed_project()
    test_recall_goal_respects_last_project()
    test_active_project_controls_goal_theme()
    test_project_completes_after_two_minimum_successes()
    test_project_completes_on_net_progress()
    test_goal_phrase_rejects_self_narrative()
    test_project_creation_rejects_meta_theme()
    test_project_records_stages()
    test_preset_theme_cannot_seed_project()
    test_memory_goals_cannot_seed_project()
    test_scrub_presets_from_output()
    test_retry_preserves_goal_source()
    test_project_gate_reports_rejection()
    test_preset_themes_persist()
    test_memory_attempts_do_not_count_toward_input_project()
    test_success_ending_goal_still_creates_project()
    test_goal_records_drive_fields()
    test_need_closure_ignores_noise()
    test_goal_updates_error_prior()
    test_need_closure_can_seed_project_without_reward_success()
    test_negation_polarity_is_not_relation()
    test_general_synonyms_and_heldout_paraphrases()
    test_gate_and_selection_persist()
    test_tiny_positive_reward_is_not_success()
    test_small_real_improvement_is_success()
    test_dialogue_memory_persists()
    print("\ndialogue tests passed")
