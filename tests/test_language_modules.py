"""Persistent language-sensor module registry tests."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.language_modules import register, verify, load  # noqa: E402


def test_register_verify_and_fallback(tmp_path):
    src = tmp_path / "model.bin"
    src.write_bytes(b"language-sensor")
    root = tmp_path / "modules"
    m = register("demo_idiom_v1", [src], {"metrics": "demo"}, root=root)
    assert m["kind"] == "language_sensor"
    assert verify("demo_idiom_v1", root)
    assert load("demo_idiom_v1", root=root)["ok"]
    (root / "demo_idiom_v1" / "model.bin").write_bytes(b"corrupted")
    assert not verify("demo_idiom_v1", root)
    r = load("demo_idiom_v1", fallback="base", root=root)
    assert not r["ok"] and r["id"] == "base"
    print("       language module verify/fallback")


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        test_register_verify_and_fallback(pathlib.Path(d))
    print("\n1/1 passed")
