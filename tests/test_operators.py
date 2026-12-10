"""Operator taxonomy / memory composition tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.cognitive_cycle import NAMES, MentalAction  # noqa: E402
from src.L5_cognition.operators import (  # noqa: E402
    ACTION_TO_CLASS, CLASS_LABELS, MISSING_CLASSES, OperatorClass,
    maintain_plan, recall_plan, remember_plan,
)


def _classes(plan):
    return {r.op_class for r in plan}


def test_remember_recipe():
    plan = remember_plan()
    classes = _classes(plan)
    assert OperatorClass.TRANSFORM in classes
    assert OperatorClass.CONSOLIDATE in classes
    assert OperatorClass.GATE in classes
    assert OperatorClass.ASSIGN in classes
    print("       remember:", [CLASS_LABELS[c] for c in classes])


def test_recall_recipe():
    plan = recall_plan()
    classes = _classes(plan)
    assert OperatorClass.ASSOCIATE in classes
    assert OperatorClass.CONSOLIDATE in classes
    assert OperatorClass.TRANSFORM in classes
    assert OperatorClass.ASSIGN in classes
    assert OperatorClass.META in classes
    print("       recall:", [CLASS_LABELS[c] for c in classes])


def test_maintain_recipe():
    plan = maintain_plan()
    classes = _classes(plan)
    assert OperatorClass.MAINTAIN in classes
    assert OperatorClass.GATE in classes
    assert OperatorClass.CONSOLIDATE in classes
    print("       maintain:", [CLASS_LABELS[c] for c in classes])


def test_every_memory_record_has_five_tuple():
    for plan in (remember_plan(), recall_plan(), maintain_plan()):
        for record in plan:
            row = record.to_dict()
            for key in ("class", "operation", "target", "structure",
                        "destination", "time_position"):
                assert key in row
    print("       all memory records carry the five-tuple fields")


def test_existing_actions_map_to_classes():
    for action in MentalAction:
        assert NAMES[action].upper() in ACTION_TO_CLASS
    print("       mapped actions; missing classes:",
          [CLASS_LABELS[c] for c in MISSING_CLASSES])


def test_self_model_records_operator_class():
    from src.L5_cognition.cognitive_cycle import CognitiveCycle
    c = CognitiveCycle(seed=23)
    c.observe("place:1", 1, tags=("place",))
    c.step()
    assert c.self_model["last_operator_class"] is not None
    print("       self-model operator class:",
          c.self_model["last_operator_class"])


if __name__ == "__main__":
    test_remember_recipe()
    test_recall_recipe()
    test_maintain_recipe()
    test_every_memory_record_has_five_tuple()
    test_existing_actions_map_to_classes()
    test_self_model_records_operator_class()
    print("\n6/6 passed")
