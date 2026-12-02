r"""heard 广播对行为的影响（副本，2026-12-02）。

注入一条真实 heard，比较：
- no_heard：不加 L3.heard 候选；
- with_heard：L3.heard 参与 top-k 广播。
同一动作规则；看 floor/区域/leave 是否改变。
不接 L6/LLM/prompt；不改真机。

Run: .\.venv\Scripts\python.exe tools\coalition_heard_action_probe.py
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
from src.L5_cognition.action import HOLD, LEAVE  # noqa: E402
from src.L5_cognition.candidates import collect_candidates  # noqa: E402
from src.L5_cognition.coalition import CoalitionWorkspace, ContentNode, top_coalitions  # noqa: E402
from src.L5_cognition.growth import GrowthNeed  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402


def tension_sum(st: Stream) -> float:
    return sum(float(t.amount) for t in (st.drive.last or []))


def load_with_heard():
    d = tempfile.mkdtemp()
    tmp = Path(d) / "heard.jsonl"
    rec = json.loads(Path("data/experience/heard.jsonl").read_text(
        encoding="utf-8").splitlines()[-1])
    tmp.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.copyfile(Path("data/state/l5.pkl"), Path(d) / "l5.pkl")
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=(Path(d) / "l5.pkl").name)
    st._heard_offset = 0
    st.poll_heard(path=str(tmp))
    return st, rec.get("text")


def run(base: Stream, with_heard: bool, seed: int) -> dict:
    st = Stream(read_config=True)
    st.__dict__.update(base.__dict__)  # shallow copy for read-only probe
    st.rng = __import__("numpy").random.default_rng(seed)
    ws = CoalitionWorkspace()
    g = GrowthNeed()
    prev = {"tension": tension_sum(st)}
    seen, leaves, min_e = set(), 0, 1.0
    for _ in range(500):
        cands = collect_candidates(st, prev, g)
        if with_heard:
            heard = getattr(st, "_last_heard", "")
            if heard:
                cands.append(ContentNode("L3.heard", ("heard", heard[:20]), 0.7, ("now",)))
        wins = top_coalitions(ws, cands, k=3)
        shown = set()
        for w in wins:
            shown.update(n.key for n in w.nodes)
        safe = float(getattr(st, "energy", 0.0)) > 0.30
        a = LEAVE if (safe and "L4.growth" in shown and g.pressure > 0.25) else HOLD
        leaves += int(a == LEAVE)
        st.actions.choose = lambda *args, **k: a
        st.landscape.set_noise_amplitude(0.02 * st.exploration_gain)
        before = set(seen)
        st.step()
        uid = st.detector.current_attractor
        new = uid is not None and int(uid) not in before
        if uid is not None:
            seen.add(int(uid))
        g.update(float(getattr(st, "energy", 0.0)), 0.25, new)
        min_e = min(min_e, float(getattr(st, "energy", 0.0)))
        prev["tension"] = tension_sum(st)
    return {"with_heard": with_heard, "min_energy": round(min_e, 4),
            "regions": len(seen), "edges": len(st.graph),
            "leave_share": round(leaves / 500, 4)}


def main() -> int:
    base, text = load_with_heard()
    rows = [run(base, h, 1000) for h in (False, True)]
    result = {"heard": text, "rows": rows,
              "note": "副本；同一个注入 heard，动作规则相同。"}
    dest = Path("data/exp/coalition_heard_action.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print("== heard 广播行为 ==")
    for r in rows:
        print(r)
    print(f"明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
