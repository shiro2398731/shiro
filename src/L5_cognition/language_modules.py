"""Persistent language-sensor module registry for the being.

A module is a language encoder/adaptation that produces signals; it is not a
task decision head. Files live under data/models/language/<id>/ with a
manifest (sha256, provenance, dev/frozen metrics, boundary). Missing or
corrupt modules fall back to a base sensor instead of silently disappearing.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODULE_ROOT = ROOT / "data" / "models" / "language"


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def register(module_id: str, source_files: list[pathlib.Path],
             metadata: dict, root: pathlib.Path | None = None) -> dict:
    root = pathlib.Path(root or MODULE_ROOT)
    dst = root / module_id
    dst.mkdir(parents=True, exist_ok=True)
    files = {}
    for src in source_files:
        src = pathlib.Path(src)
        target = dst / src.name
        shutil.copy2(src, target)
        files[src.name] = {"sha256": _sha256(target), "bytes": target.stat().st_size}
    manifest = {
        "id": module_id,
        "version": int(time.time()),
        "kind": "language_sensor",
        "boundary": "仅作语言/语义输入；不得将其分类头作为最终判断",
        "files": files,
        "metadata": metadata,
    }
    (dst / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def verify(module_id: str, root: pathlib.Path | None = None) -> bool:
    root = pathlib.Path(root or MODULE_ROOT)
    d = root / module_id
    mp = d / "manifest.json"
    if not mp.exists():
        return False
    try:
        m = json.loads(mp.read_text(encoding="utf-8"))
        for name, info in m["files"].items():
            p = d / name
            if not p.exists() or _sha256(p) != info["sha256"]:
                return False
        return True
    except Exception:
        return False


def load(module_id: str, fallback: str = "base",
         root: pathlib.Path | None = None) -> dict:
    root = pathlib.Path(root or MODULE_ROOT)
    d = root / module_id
    if not verify(module_id, root):
        return {"id": fallback, "ok": False,
                "path": str(root / module_id), "reason": "missing_or_checksum_mismatch"}
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    return {"id": module_id, "ok": True, "path": str(d), "manifest": m}


def list_modules(root: pathlib.Path | None = None) -> list[dict]:
    root = pathlib.Path(root or MODULE_ROOT)
    if not root.exists():
        return []
    return [{"id": p.name, "ok": verify(p.name, root),
             "path": str(p)} for p in root.iterdir() if p.is_dir()]
