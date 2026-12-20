"""Stage II S2-52: read-only isolation audit — candidate must not be wired into live src."""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.instinct_research import TrustProbePolicy  # noqa: E402

OUT = ROOT / "data/experiments/stage_ii_isolation_audit.json"


def main():
    src = ROOT / "src"
    candidate_names = ("instinct_research", "TrustProbePolicy")
    live_hits = []
    for p in sorted(src.rglob("*.py")):
        if p.resolve() == (ROOT / "src/L5_cognition/instinct_research.py").resolve():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for i, line in enumerate(text.splitlines(), 1):
            if any(n in line for n in candidate_names):
                live_hits.append({"file": str(p.relative_to(ROOT)), "line": i, "text": line.strip()[:160]})
    tools = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "tools").glob("stage_ii_*.py"))
    docs = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "docs").glob("2026-12-2*stage_ii*.md"))
    # deterministic policy smoke sequence
    pol = TrustProbePolicy()
    steps = []
    steps.append({"allows_high_trial1": pol.allows(True, 1)})
    pol.observe_outcome(True, explored=True, injured=True)
    steps.append({"after_injury": {"trust": pol.trust, "interval": pol.interval}})
    pol.observe_outcome(True, explored=True, injured=True)
    steps.append({"after_second_injury": {"trust": pol.trust, "interval": pol.interval}})
    steps.append({"allows_high_trial60": pol.allows(True, 60)})
    pol.observe_outcome(True, explored=True, injured=False)
    steps.append({"after_safe_probe": {"trust": pol.trust, "interval": pol.interval}})
    out = {"note": "Read-only isolation audit; no live P2/Stream edits.",
           "candidate_module": "src/L5_cognition/instinct_research.py",
           "lib_sha256": hashlib.sha256((ROOT / "src/L5_cognition/instinct_research.py").read_bytes()).hexdigest(),
           "live_src_references_to_candidate": live_hits,
           "candidate_is_isolated": len(live_hits) == 0,
           "tools_stage_ii_count": len(tools),
           "docs_stage_ii_count": len(docs),
           "policy_smoke": steps}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
