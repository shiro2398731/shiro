"""Task-level persistent registry for internal task heads.

Each task head gets versioned files, a manifest with sha256/metrics/boundary,
a current pointer, rollback, verification and a byte capacity budget. Task
heads decide; external encoders are only signal providers (never stored here).
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
TASK_ROOT = ROOT / "data" / "models" / "tasks"
CAPACITY_BYTES = 100 * 1024 * 1024  # configurable budget for persistent heads


def _sha(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def register(task_id: str, files: list[pathlib.Path], metadata: dict,
             root: pathlib.Path | None = None) -> dict:
    root = pathlib.Path(root or TASK_ROOT)
    version = f"v{int(time.time() * 1000)}"
    vdir = root / task_id / "versions" / version
    vdir.mkdir(parents=True, exist_ok=True)
    finfo = {}
    for src in files:
        src = pathlib.Path(src)
        target = vdir / src.name
        shutil.copy2(src, target)
        finfo[src.name] = {"sha256": _sha(target), "bytes": target.stat().st_size}
    m = {"id": task_id, "version": version, "kind": "internal_task_head",
         "boundary": "内部模块作最终判定；编码器只作信号输入",
         "files": finfo, "metadata": metadata}
    (vdir / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    current = root / task_id / "current.json"
    previous = root / task_id / "previous.json"
    if current.exists():
        previous.write_text(current.read_text(encoding="utf-8"), encoding="utf-8")
    current.write_text(json.dumps({"version": version}, ensure_ascii=False), encoding="utf-8")
    return m


def _version(task_id: str, root: pathlib.Path) -> str | None:
    p = root / task_id / "current.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8")).get("version")


def verify(task_id: str, root: pathlib.Path | None = None) -> bool:
    root = pathlib.Path(root or TASK_ROOT)
    v = _version(task_id, root)
    if not v:
        return False
    d = root / task_id / "versions" / v
    try:
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        for n, info in m["files"].items():
            p = d / n
            if not p.exists() or _sha(p) != info["sha256"]:
                return False
        return True
    except Exception:
        return False


def load(task_id: str, fallback: str = "none",
         root: pathlib.Path | None = None) -> dict:
    root = pathlib.Path(root or TASK_ROOT)
    if not verify(task_id, root):
        return {"id": fallback, "ok": False, "reason": "missing_or_checksum"}
    v = _version(task_id, root)
    d = root / task_id / "versions" / v
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    return {"id": task_id, "ok": True, "path": str(d), "version": v, "manifest": m}


def rollback(task_id: str, root: pathlib.Path | None = None) -> str | None:
    root = pathlib.Path(root or TASK_ROOT)
    cur = root / task_id / "current.json"
    prev = root / task_id / "previous.json"
    if not cur.exists() or not prev.exists():
        return None
    old = json.loads(cur.read_text(encoding="utf-8"))
    newer = json.loads(prev.read_text(encoding="utf-8"))
    cur.write_text(json.dumps(newer), encoding="utf-8")
    prev.write_text(json.dumps(old), encoding="utf-8")
    return newer.get("version")


def capacity(root: pathlib.Path | None = None,
             limit: int = CAPACITY_BYTES) -> dict:
    root = pathlib.Path(root or TASK_ROOT)
    used = 0
    tasks = []
    if root.exists():
        for p in root.iterdir():
            if p.is_dir():
                v = _version(p.name, root)
                if not v:
                    continue
                d = p / "versions" / v
                n = sum((f.stat().st_size for f in d.rglob("*") if f.is_file()))
                used += n
                tasks.append({"id": p.name, "bytes": n, "version": v})
    return {"used_bytes": used, "limit_bytes": limit,
            "remaining_bytes": max(0, limit - used), "tasks": tasks}
