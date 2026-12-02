r"""真实 heard 进入 coalition（副本，2026-12-02）。

从 data/experience/heard.jsonl 取一条真实记录，投进副本 Stream，
再让 L3(heard) + L4(growth/drive) + L5(区域) 一起竞争。
看是否形成多来源束，而不是只有位置。

不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools\coalition_heard_probe.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L3_memory.heard import HeardMemory  # noqa: E402
from src.L5_cognition.candidates import collect_candidates  # noqa: E402
from src.L5_cognition.coalition import CoalitionWorkspace, ContentNode, top_coalitions  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def main() -> int:
    src = Path("data/experience/heard.jsonl")
    if not src.exists():
        print("no heard records")
        return 1
    lines = [ln for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
    rec = json.loads(lines[-1])
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "heard.jsonl"
        tmp.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
        shutil.copyfile(Path("data/state/l5.pkl"), Path(d) / "l5.pkl")
        st = Stream(read_config=True)
        assert persist.load_l5(st, name=(Path(d) / "l5.pkl").name)
        st._heard_offset = 0
        n = st.poll_heard(path=str(tmp))
        print("heard injected", n, "text", rec.get("text"))
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    ws = CoalitionWorkspace()
    broadcasts = []
    for step in range(20):
        cands = collect_candidates(st, prev, g)
        # L3 heard 内容也提交（如果本步仍在最近 heard）
        heard = getattr(st, "_last_heard", "")
        if heard:
            cands.append(ContentNode("L3.heard", ("heard", heard[:20]), 0.7, ("now",)))
        wins = top_coalitions(ws, cands, k=3)
        sources = set()
        for w in wins:
            sources.update(n.key for n in w.nodes)
        broadcasts.append(sorted(sources))
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        st.step()
        g.update(float(getattr(st, "energy", 0.0)), 0.25, False)
        prev["tension"] = tension_sum(st)
    multi = sum(1 for b in broadcasts if len(b) > 1)
    result = {"injected": rec.get("text"), "steps": 20,
              "multi_source_rounds": multi,
              "broadcasts": broadcasts,
              "note": "副本；真实 heard 内容 + 层候选。"}
    dest = Path("data/exp/coalition_heard_probe.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("multi_source_rounds", multi)
    print("sample", broadcasts[:5])
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
