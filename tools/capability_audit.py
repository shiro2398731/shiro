r"""Read-only capability audit from E1 (2026-12-05).

Reports three separate things, never one score:
  available  : RECALL exists in the action space (code-level)
  selected   : E1 action == recall
  consequence: recall_hit true / prediction present

Run: .\.venv\Scripts\python.exe tools\capability_audit.py
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L3_memory.experience import ExperienceLedger  # noqa: E402
from src.L5_cognition.action import NAMES  # noqa: E402


def main() -> int:
    rows = ExperienceLedger().read()
    actions = collections.Counter(r.get("action") for r in rows)
    recent = rows[-500:]
    recall_rows = [r for r in rows if r.get("action") == "recall"]
    recent_recall = [r for r in recent if r.get("action") == "recall"]
    hits = [r for r in recall_rows if r.get("pre", {}).get("recall_hit") is True]
    preds = [r for r in recall_rows
             if r.get("pre", {}).get("recall_prediction") is not None]
    values = None
    for r in reversed(rows):
        v = r.get("pre", {}).get("action_values")
        if v is not None:
            values = v
            break
    out = {
        "rows": len(rows),
        "available_actions": sorted(NAMES.values()),
        "actions_all": dict(actions),
        "actions_last500": dict(collections.Counter(r.get("action") for r in recent)),
        "recall_selected": len(recall_rows),
        "recall_selected_last500": len(recent_recall),
        "recall_predictions": len(preds),
        "recall_hits": len(hits),
        "recall_hit_rate": (len(hits) / len(preds) if preds else None),
        "latest_action_values": values,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
