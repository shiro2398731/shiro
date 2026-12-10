"""Representation grammar / ownership tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.representation import (  # noqa: E402
    InvalidRepresentation, Owner, OwnershipError, StateStore, validate,
)
from src.L5_cognition.framework.state import (  # noqa: E402
    InfoState, RepresentationKind,
)


def test_atom_grammar():
    st = InfoState(content="x", handle="a", kind=RepresentationKind.ATOM)
    assert not validate(st)
    bad = InfoState(content="x", handle="b", kind=RepresentationKind.ATOM,
                    refs=("a",))
    assert validate(bad)
    print("       atom grammar")


def test_relation_needs_two_refs():
    bad = InfoState(content="rel", handle="r", kind=RepresentationKind.RELATION,
                    refs=("a",))
    assert validate(bad)
    ok = InfoState(content="rel", handle="r2", kind=RepresentationKind.RELATION,
                   refs=("a", "b"))
    assert not validate(ok)
    print("       relation needs two refs")


def test_ownership_rejects_wrong_writer():
    store = StateStore()
    st = InfoState(content="x", handle="a", kind=RepresentationKind.ATOM)
    store.register(st, Owner.WORKSPACE)
    try:
        store.write("a", st, Owner.LONG_TERM)
    except OwnershipError:
        print("       wrong owner rejected")
        return
    raise AssertionError("wrong owner accepted")


def test_version_and_snapshot_are_isolated():
    store = StateStore()
    st = InfoState(content="x", handle="a", kind=RepresentationKind.ATOM)
    store.register(st, Owner.WORKSPACE)
    write = InfoState(content="y", handle="a", kind=RepresentationKind.ATOM)
    got = store.write("a", write, Owner.WORKSPACE)
    assert got.version == 2
    snap = store.snapshot()
    snap["a"].content = "corrupt"
    assert store.read("a").content == "y"
    print("       version increments, snapshots isolated")


def test_invalid_handle_rejected():
    store = StateStore()
    st = InfoState(content="x", handle="", kind=RepresentationKind.ATOM)
    try:
        store.register(st, Owner.WORKSPACE)
    except InvalidRepresentation:
        print("       missing handle rejected")
        return
    raise AssertionError("missing handle accepted")


if __name__ == "__main__":
    test_atom_grammar()
    test_relation_needs_two_refs()
    test_ownership_rejects_wrong_writer()
    test_version_and_snapshot_are_isolated()
    test_invalid_handle_rejected()
    print("\n5/5 passed")
