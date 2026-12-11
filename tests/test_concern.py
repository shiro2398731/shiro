"""Prediction-error concern tests (2026-12-09)."""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.cognitive_cycle import CognitiveCycle  # noqa: E402


def test_conflict_creates_concern():
    c = CognitiveCycle(seed=12)
    c.observe("place:1", 10, tags=("place",))
    assert not c.unresolved_concerns()
    c.observe("place:1", 12, tags=("place",))
    rows = c.unresolved_concerns()
    assert len(rows) == 1
    assert rows[0]["key"] == "place:1"
    assert rows[0]["tension"] >= 0.5
    print("       prediction conflict:", rows[0]["id"], rows[0]["tension"])


def test_concern_survives_reload():
    tmp = pathlib.Path(tempfile.mkdtemp())
    path = tmp / "cognitive.json"
    c = CognitiveCycle(seed=13)
    c.observe("place:1", 10)
    c.observe("place:1", 12)
    c.save(path)
    d = CognitiveCycle.load(path)
    assert d is not None
    assert len(d.unresolved_concerns()) == 1
    print("       concern persisted:", d.unresolved_concerns()[0]["id"])


def test_concern_does_not_force_speech():
    c = CognitiveCycle(enable_express=False, seed=14)
    c.observe("place:1", 10)
    c.observe("place:1", 12)
    for _ in range(20):
        c.step()
    assert c.last_output is None
    print("       concern present, output still None")


def test_prediction_api_does_not_create_false_concern():
    c = CognitiveCycle(seed=15)
    c.observe_prediction("region", 10, 10)
    assert not c.unresolved_concerns()
    c.observe_prediction("region", 10, 12)
    assert len(c.unresolved_concerns()) == 1
    print("       prediction API only fires on mismatch")


def test_reconcile_resolves_highest_concern():
    c = CognitiveCycle(seed=16)
    c.observe_prediction("region", 10, 12)
    assert len(c.unresolved_concerns()) == 1
    c._reconcile()
    assert not c.unresolved_concerns()
    print("       reconcile accepted the observed state")


def test_correct_prediction_auto_resolves():
    c = CognitiveCycle(seed=17)
    c.observe_prediction("region", 10, 12)
    assert len(c.unresolved_concerns()) == 1
    c.observe_prediction("region", 12, 12)
    assert not c.unresolved_concerns()
    assert c.concerns["prediction:region"]["resolved"] is True
    print("       correct prediction auto-resolved the concern")


def test_observe_text_creates_distinct_concerns():
    c = CognitiveCycle(seed=20)
    c.observe_text("甲")
    c.observe_text("乙")
    rows = c.unresolved_concerns()
    assert len(rows) == 2, rows
    assert len({r["key"] for r in rows}) == 2
    print("       distinct language concerns:", [r["key"] for r in rows])


def test_concern_capacity_trims_lowest():
    c = CognitiveCycle(seed=18, concern_capacity=8)
    for i in range(20):
        c.observe_prediction(f"key{i}", 1, 2)
    assert len(c.concerns) <= 8
    print("       concern pool bounded:", len(c.concerns))


def test_loaded_concern_pool_is_trimmed():
    tmp = pathlib.Path(tempfile.mkdtemp())
    path = tmp / "cognitive.json"
    c = CognitiveCycle(seed=19, concern_capacity=100)
    for i in range(20):
        c.observe_prediction(f"key{i}", 1, 2)
    c.save(path)
    d = CognitiveCycle.load(path, concern_capacity=8)
    assert d is not None
    assert len(d.concerns) <= 8
    print("       loaded concern pool bounded:", len(d.concerns))


def test_repeated_error_updates_expected():
    c = CognitiveCycle(seed=19)
    c.observe_prediction("region", 10, 12)
    c.observe_prediction("region", 11, 13)
    row = c.concerns["prediction:region"]
    assert row["expected"] == "11"
    assert row["actual"] == "13"
    c.observe_prediction("region", 13, 13)
    assert not c.unresolved_concerns()
    print("       repeated error keeps latest expected; match resolves")


def test_repeated_conflict_habituates():
    c = CognitiveCycle(seed=20, concern_habituation_hits=4)
    for i in range(4):
        c.observe_prediction("region", 10 + i, 20 + i)
    row = c.concerns["prediction:region"]
    assert bool(row["resolved"]) is True
    assert row.get("resolution") == "habituated"
    assert not c.unresolved_concerns()
    print("       repeated conflict habituated, not permanent")


if __name__ == "__main__":
    test_conflict_creates_concern()
    test_prediction_api_does_not_create_false_concern()
    test_concern_survives_reload()
    test_concern_does_not_force_speech()
    test_reconcile_resolves_highest_concern()
    test_correct_prediction_auto_resolves()
    test_concern_capacity_trims_lowest()
    test_loaded_concern_pool_is_trimmed()
    test_repeated_error_updates_expected()
    test_repeated_conflict_habituates()
    print("\n10/10 passed")
