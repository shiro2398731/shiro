"""Capability catalog integrity tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.capability_catalog import counts, list_tasks, get  # noqa: E402


def test_catalog_complete():
    tasks = list_tasks()
    assert counts()["total"] == len(tasks) >= 10
    assert counts()["pass"] >= 5
    ids = {t["id"] for t in tasks}
    assert {"ocnli", "lcqmc", "cmrc", "chnsenticorp", "weibo_senti", "thucnews", "csl_keyword_verification", "idiom_definition_retrieval", "idiom_chain"} <= ids
    assert all(t.get("status") in ("pass", "fail") for t in tasks)
    assert get("ocnli")["self_contained"] is False
    assert get("cmrc")["self_contained"] is False
    assert get("chnsenticorp")["self_contained"] is True
    ids_list = [t["id"] for t in tasks]
    assert len(ids_list) == len(set(ids_list)), "duplicate task ids"
    req = {"id", "family", "dataset", "frozen", "source", "head",
           "self_contained", "metric", "target", "status", "repro"}
    for t in tasks:
        assert req <= set(t), (t.get("id"), req - set(t))
        assert isinstance(t["self_contained"], bool)
        assert t["status"] in ("pass", "fail")
        assert t["metric"] and t["target"] and t["repro"]
    assert counts()["total"] >= 60
    print("       capability catalog fields/self-contained flags/unique ids")


if __name__ == "__main__":
    test_catalog_complete()
    print("\n1/1 passed")
