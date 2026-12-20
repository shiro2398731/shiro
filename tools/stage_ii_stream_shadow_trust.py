"""Stage II S2-47: trust/probe/backoff shadow on a temporary Stream copy loaded from live l5 (read-only)."""
from __future__ import annotations

import hashlib
import json
import pathlib
import pickle
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.common import persist  # noqa: E402
from src.L5_cognition.instinct_research import shadow_trust_body_rollout  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_stream_shadow_trust_results.json"


def main():
    live = ROOT / "data/state/l5.pkl"
    before = hashlib.sha256(live.read_bytes()).hexdigest()
    tmpdir = pathlib.Path(tempfile.mkdtemp())
    tmp_l5 = tmpdir / "l5.pkl"
    shutil.copy2(live, tmp_l5)
    payload = pickle.loads(tmp_l5.read_bytes())
    stream = Stream(dim=128, seed=0)
    persist.apply_l5_payload(stream, payload)
    energy = float(getattr(stream, "energy", payload.get("energy", 0.5)))
    growth = float(getattr(getattr(stream, "growth", None), "pressure", 0.0))
    tension = float(getattr(stream, "_tension_now", 0.0))
    hist = [float(x) for x in (list(getattr(stream, "_tension_history", []) or [])[-64:] or payload.get("tension_history") or [])]
    if not hist:
        hist = [tension or 1.0]
    if tension <= 0.0:
        tension = hist[-1]
    out = {"note": "Shadow only: temporary Stream copy loaded from live l5 snapshot; synthetic cue/outcome scenarios; not live P2 behavior/evidence.",
           "live_l5_sha256_before": before,
           "live_l5_sha256_after": hashlib.sha256(live.read_bytes()).hexdigest(),
           "temp_stream_loaded": True,
           "real_snapshot": {"energy": energy, "growth_pressure": growth,
                             "tension_now": tension, "tension_history_n": len(hist),
                             "tension_median": sorted(hist)[len(hist) // 2] if hist else None},
           "scenarios": []}
    for scenario in ("heal", "worsen"):
        r = shadow_trust_body_rollout(energy, growth, tension, hist, scenario=scenario, steps=240, seed=0)
        out["scenarios"].append(r)
    out["live_l5_unchanged"] = (out["live_l5_sha256_before"] == out["live_l5_sha256_after"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
