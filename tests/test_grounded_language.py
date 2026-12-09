"""Grounded proto-language tests (2026-12-08)."""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L6_expression.grounded import GroundedLanguage  # noqa: E402


def test_hearing_does_not_speak():
    tmp = pathlib.Path(tempfile.mkdtemp())
    g = GroundedLanguage(out_dir=tmp, state_path=tmp / "grounded.json")
    tags = g.hear("妈妈在吗")
    assert "presence" in tags
    assert g.pending is not None
    assert g.spoken == 0
    print("       hearing updates tags without immediate speech")


def test_expression_is_grounded_and_optional():
    tmp = pathlib.Path(tempfile.mkdtemp())
    g = GroundedLanguage(out_dir=tmp, state_path=tmp / "grounded.json")
    g.hear("妈妈在吗")
    phrase = g.express()
    assert phrase == "我在"
    assert g.pending is None and g.spoken == 1
    assert g.express() is None
    print("       grounded phrase, then silence")


def test_greeting_is_short_and_grounded():
    tmp = pathlib.Path(tempfile.mkdtemp())
    g = GroundedLanguage(out_dir=tmp, state_path=tmp / "grounded.json")
    g.hear("你好？")
    assert g.express() == "你好"
    print("       greeting -> 你好")


def test_identity_is_silent():
    tmp = pathlib.Path(tempfile.mkdtemp())
    g = GroundedLanguage(out_dir=tmp, state_path=tmp / "grounded.json")
    g.hear("你是谁")
    assert g.express() is None
    print("       identity question is silent (no name yet)")


def test_fast_mapping_of_unknown_token():
    tmp = pathlib.Path(tempfile.mkdtemp())
    g = GroundedLanguage(out_dir=tmp, state_path=tmp / "grounded.json")
    g.hear("妈妈背背")
    assert g.learned >= 1
    assert g.express() == "妈妈"
    tags = g.hear("背背")
    assert "caregiver" in tags
    assert g.express() == "妈妈"
    print("       fast mapping learned an unknown token")


def test_grounded_state_persists():
    tmp = pathlib.Path(tempfile.mkdtemp())
    path = tmp / "grounded.json"
    g = GroundedLanguage(out_dir=tmp, state_path=path)
    g.hear("妈妈背背")
    g2 = GroundedLanguage(out_dir=tmp, state_path=path)
    tags = g2.hear("背背")
    assert "caregiver" in tags
    assert g2.learned >= 1
    print("       learned associations survive reload")


if __name__ == "__main__":
    test_hearing_does_not_speak()
    test_expression_is_grounded_and_optional()
    test_greeting_is_short_and_grounded()
    test_identity_is_silent()
    test_fast_mapping_of_unknown_token()
    test_grounded_state_persists()
    print("\n6/6 passed")
