"""Validate Stage II candidate registry against files/tests/live source imports (read-only)."""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
REG = ROOT / "docs/stage_ii_candidate_registry.json"
OUT = ROOT / "data/experiments/stage_ii_candidate_registry_check.json"


def check_registry(registry: dict | None = None) -> dict:
    reg = registry or json.loads(REG.read_text(encoding="utf-8"))
    live_text = "\n".join((ROOT / f).read_text(encoding="utf-8", errors="replace")
                          for f in reg.get("live_files_checked", []))
    errors = []
    rows = []
    names = set()
    for m in reg.get("modules", []):
        name = m.get("name"); path = m.get("path"); status = m.get("status")
        if name in names:
            errors.append({"module": name, "error": "duplicate_name"})
        names.add(name)
        if status not in ("live_integrated", "isolated_toy"):
            errors.append({"module": name, "error": "invalid_status"})
        exists = bool(path) and (ROOT / path).exists()
        if not exists:
            errors.append({"module": name, "error": "missing_module_file"})
        missing_tests = [t for t in m.get("primary_tests", []) if not (ROOT / t).exists()]
        if missing_tests:
            errors.append({"module": name, "error": "missing_tests", "tests": missing_tests})
        referenced = bool(name) and name in live_text
        expected = status == "live_integrated"
        if referenced != expected:
            errors.append({"module": name, "error": "live_wiring_mismatch",
                           "status": status, "referenced_in_checked_live_files": referenced})
        rows.append({"name": name, "status": status, "stage": m.get("stage"),
                     "exists": exists, "referenced_in_live": referenced,
                     "primary_tests": len(m.get("primary_tests", []))})
    return {"ok": not errors, "registry_updated": reg.get("updated"),
            "modules": len(rows), "live_integrated": sorted(r["name"] for r in rows if r["status"] == "live_integrated"),
            "isolated": sorted(r["name"] for r in rows if r["status"] == "isolated_toy"),
            "errors": errors, "rows": rows,
            "note": "Read-only check of registry vs module/test files and live P2 source references; no live changes."}


def main():
    out = check_registry()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
