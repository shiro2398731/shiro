"""Semantic responder unit tests (no network)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.semantic import SemanticResponder  # noqa: E402


def test_unavailable_without_key():
    r = SemanticResponder(api_key="")
    assert not r.available
    assert r.reply("你好") is None
    print("       semantic unavailable without key")


def test_enabled_with_key_but_no_call_without_key():
    r = SemanticResponder(api_key="x")
    assert r.available
    print("       semantic enabled flag")


def test_semantic_operator_composition():
    from src.L5_cognition.framework.composition import compose, CompositionRunner
    from src.L5_cognition.framework.executor import OperatorExecutor
    from src.L5_cognition.framework.state import InfoState
    from src.L5_cognition.operators import OperatorClass, OperatorRecord
    record = OperatorRecord(
        OperatorClass.GENERATE, "semantic_reply",
        "target", "none", "workspace", "online")
    ex = OperatorExecutor(semantic_generator=lambda text: "好呀")
    res = CompositionRunner(ex).run(
        compose("sem", [record]),
        [InfoState(content="来吗", handle="p")])
    assert res.ok
    assert res.results[-1].state.content == "好呀"
    print("       semantic is an operator composition")


def test_memory_candidate_is_operator_composition():
    from src.L5_cognition.framework.composition import compose, CompositionRunner
    from src.L5_cognition.framework.executor import OperatorExecutor
    from src.L5_cognition.framework.state import InfoState
    from src.L5_cognition.operators import OperatorClass, OperatorRecord
    record = OperatorRecord(
        OperatorClass.CONSOLIDATE, "candidate",
        "target", "none", "workspace", "online")
    ex = OperatorExecutor(memory_candidate_provider=lambda text: "妈在")
    res = CompositionRunner(ex).run(
        compose("mem", [record]),
        [InfoState(content="妈妈在吗", handle="m")])
    assert res.ok
    assert res.results[-1].state.content == "妈在"
    print("       memory candidate is an operator composition")


def test_memory_pipeline_is_two_operator_composition():
    from src.L5_cognition.framework.composition import compose, CompositionRunner
    from src.L5_cognition.framework.executor import OperatorExecutor
    from src.L5_cognition.framework.state import InfoState
    from src.L5_cognition.operators import OperatorClass, OperatorRecord
    retrieve = OperatorRecord(
        OperatorClass.CONSOLIDATE, "retrieve_pool",
        "target", "none", "workspace", "online")
    match = OperatorRecord(
        OperatorClass.ASSOCIATE, "match_pool",
        "target", "similarity", "workspace", "online")
    ex = OperatorExecutor(
        memory_pool_provider=lambda prompt: {
            "current": prompt, "pool": [{"source": "fake", "text": "好呀"}]},
        memory_matcher=lambda data: data["pool"][0]["text"])
    res = CompositionRunner(ex).run(
        compose("mem", [retrieve, match], edges=((0, 1),)),
        [InfoState(content="来吗", handle="p")])
    assert res.ok
    assert res.results[-1].state.content == "好呀"
    print("       memory pipeline is retrieve->match composition")


def test_memory_pipeline_is_three_operator_composition():
    from src.L5_cognition.framework.composition import compose, CompositionRunner
    from src.L5_cognition.framework.executor import OperatorExecutor
    from src.L5_cognition.framework.state import InfoState
    from src.L5_cognition.operators import OperatorClass, OperatorRecord
    hot = OperatorRecord(
        OperatorClass.CONSOLIDATE, "retrieve_hot",
        "target", "none", "workspace", "online")
    archive = OperatorRecord(
        OperatorClass.CONSOLIDATE, "retrieve_archive",
        "target", "none", "workspace", "online")
    match = OperatorRecord(
        OperatorClass.ASSOCIATE, "match_pool",
        "target", "similarity", "workspace", "online")
    ex = OperatorExecutor(
        memory_pool_provider=lambda prompt: {
            "current": prompt, "pool": [{"source": "hot", "text": "好呀"}]},
        memory_archive_provider=lambda data: data,
        memory_matcher=lambda data: data["pool"][0]["text"])
    res = CompositionRunner(ex).run(
        compose("mem", [hot, archive, match], edges=((0, 1), (1, 2))),
        [InfoState(content="来吗", handle="p")])
    assert res.ok
    assert res.results[-1].state.content == "好呀"
    print("       memory pipeline is hot->archive->match")


def test_semantic_failure_returns_none():
    r = SemanticResponder(
        api_key="x", base_url="http://127.0.0.1:9/chat", timeout_s=0.5)
    assert r.reply("你好") is None
    assert r.failures == 1
    print("       semantic connection failure is contained")


def test_encode_turn_is_operator_composition():
    from src.L5_cognition.framework.composition import compose, CompositionRunner
    from src.L5_cognition.framework.executor import OperatorExecutor, OperatorContext
    from src.L5_cognition.framework.state import InfoState
    from src.L5_cognition.operators import OperatorClass, OperatorRecord
    seen = []
    rec = OperatorRecord(
        OperatorClass.CONSOLIDATE, "encode_turn",
        "target", "none", "long_term", "online")
    ex = OperatorExecutor(memory_encoder=lambda body, meta:
                          seen.append((body, meta.get("salience"))))
    res = CompositionRunner(ex).run(
        compose("enc", [rec]),
        [InfoState(content="记住", handle="h")],
        context=OperatorContext(meta={"salience": 4}))
    assert res.ok and seen == [("记住", 4)]
    print("       encode_turn is an operator composition")


def test_decay_is_operator_composition():
    from src.L5_cognition.framework.composition import compose, CompositionRunner
    from src.L5_cognition.framework.executor import OperatorExecutor, OperatorContext
    from src.L5_cognition.framework.state import InfoState
    from src.L5_cognition.operators import OperatorClass, OperatorRecord
    got = []
    rec = OperatorRecord(
        OperatorClass.CONSOLIDATE, "decay_turns",
        "target", "none", "long_term", "online")
    ex = OperatorExecutor(memory_decay=lambda factor: got.append(factor) or 3)
    res = CompositionRunner(ex).run(
        compose("decay", [rec]),
        [InfoState(content="d", handle="m")],
        context=OperatorContext(value=0.98))
    assert res.ok and got == [0.98]
    print("       decay is an operator composition")


def test_consolidate_pending_is_operator_composition():
    from src.L5_cognition.framework.composition import compose, CompositionRunner
    from src.L5_cognition.framework.executor import OperatorExecutor
    from src.L5_cognition.framework.state import InfoState
    from src.L5_cognition.operators import OperatorClass, OperatorRecord
    rec = OperatorRecord(
        OperatorClass.CONSOLIDATE, "consolidate_pending",
        "target", "none", "long_term", "online")
    ex = OperatorExecutor(memory_consolidator=lambda: {"text": "trace"})
    res = CompositionRunner(ex).run(
        compose("cons", [rec]),
        [InfoState(content="c", handle="m")])
    assert res.ok
    assert res.results[-1].state.meta["consolidated"] is True
    print("       consolidate_pending is an operator composition")


if __name__ == "__main__":
    test_unavailable_without_key()
    test_enabled_with_key_but_no_call_without_key()
    test_semantic_operator_composition()
    test_memory_candidate_is_operator_composition()
    test_memory_pipeline_is_two_operator_composition()
    test_memory_pipeline_is_three_operator_composition()
    test_semantic_failure_returns_none()
    test_encode_turn_is_operator_composition()
    test_decay_is_operator_composition()
    test_consolidate_pending_is_operator_composition()
    print("\n10/10 passed")
