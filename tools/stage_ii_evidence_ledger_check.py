"""Validate Stage II evidence ledger paths, statuses, scope and live-registry consistency."""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "docs/stage_ii_evidence_ledger.json"
REGISTRY = ROOT / "docs/stage_ii_candidate_registry.json"
OUT = ROOT / "data/experiments/stage_ii_evidence_ledger_check.json"
REQUIRED = ("id", "module", "scope", "status", "tests", "docs", "summary")


def check_ledger(ledger: dict | None = None) -> dict:
    if ledger is None:
        ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    live_names = {m["name"] for m in reg.get("modules", []) if m.get("status") == "live_integrated"}
    live_paths = {m["path"] for m in reg.get("modules", []) if m.get("status") == "live_integrated"}
    allowed = set((ledger.get("status_legend") or {}).keys())
    errors = []
    ids = set()
    status_counts = {}
    for e in ledger.get("entries", []):
        eid = e.get("id")
        for f in REQUIRED:
            if f not in e or not e.get(f):
                errors.append({"id": eid, "error": "missing_field", "field": f})
        if eid in ids:
            errors.append({"id": eid, "error": "duplicate_id"})
        ids.add(eid)
        if e.get("status") not in allowed:
            errors.append({"id": eid, "error": "unknown_status", "status": e.get("status")})
        status_counts[e.get("status")] = status_counts.get(e.get("status"), 0) + 1
        if e.get("scope") not in ("isolated_toy", "live_integrated"):
            errors.append({"id": eid, "error": "invalid_scope"})
        mod = e.get("module", "")
        if not (ROOT / mod).exists() or not mod.startswith("src/L5_cognition/"):
            errors.append({"id": eid, "error": "missing_or_bad_module", "path": mod})
        for t in e.get("tests", []):
            if not t.startswith("tests/") or not (ROOT / t).exists():
                errors.append({"id": eid, "error": "missing_or_bad_test", "path": t})
        for d in e.get("docs", []):
            if not d.startswith("docs/") or not (ROOT / d).exists():
                errors.append({"id": eid, "error": "missing_or_bad_doc", "path": d})
        declared_live = e.get("scope") == "live_integrated"
        is_live = mod in live_paths
        if declared_live != is_live:
            errors.append({"id": eid, "error": "scope_registry_mismatch", "module": mod,
                           "declared_live": declared_live, "registry_live": is_live})
        if declared_live and e.get("status") != "engineering_verified":
            errors.append({"id": eid, "error": "live_entry_must_be_engineering_verified"})
        if not declared_live and e.get("status") == "engineering_verified":
            errors.append({"id": eid, "error": "isolated_entry_cannot_be_engineering_verified"})
    if not ledger.get("entries"):
        errors.append({"id": None, "error": "empty_ledger"})
    return {"ok": not errors, "entries": len(ledger.get("entries", [])),
            "status_counts": status_counts, "live_integrated_modules": sorted(live_names),
            "errors": errors,
            "note": "Read-only validation of evidence ledger paths/status/scope vs candidate registry; synthetic evidence remains synthetic."}


def main():
    out = check_ledger()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
