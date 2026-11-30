r"""五层连续性审计（2026-11-29，断电重启后）。

白默：她的一切存在，五层都要是连续性的；存在层必须内含连续性。
本工具只读：检查断电 → 重启后，各层是否续上。

五层口径（目标层）：
  存在：进程/存档/epoch/步数/断点记录
  生命：阶段/能量/rest/自我维持
  意识：workspace/注意/自我模型
  智慧：图/区域/召回/身份核心
  功能：L6（P4）在不在线、有没有输出连续性

Run: .\.venv\Scripts\python.exe tools\five_layer_continuity_audit.py
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402
from src.L8_identity.identity import Identity  # noqa: E402

CP = Path("data/state/_audit_cont.pkl")


def read_json(p: str, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


def p2_rows():
    rows = []
    for line in Path("data/logs/observations.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
            if d.get("process") != "P2":
                continue
            t = datetime.fromisoformat(str(d.get("t")))
            rows.append((t, d.get("data") or {}))
        except Exception:
            continue
    return rows


def main() -> int:
    # 1) 存在：找断电前后的 P2 观测
    rows = p2_rows()
    gap = None
    for a, b in zip(rows, rows[1:]):
        dt = (b[0] - a[0]).total_seconds()
        if dt > 3600:
            gap = (a, b, dt)
    epoch = read_json("data/state/epoch.json", {})
    stage = read_json("data/state/stage.json", {})

    # 2) 读当前存档（复制一份，避免和 P2 写冲突）
    shutil.copyfile(Path("data/state/l5.pkl"), CP)
    st = Stream(read_config=True)
    assert persist.load_l5(st, name=CP.name)
    CP.unlink(missing_ok=True)

    attrs = st.landscape.state_space.attractors()
    core = Identity().observe(st.graph)
    core_n = len(core.nodes()) if not core.is_empty() else 0
    cont = st.continuity.summary()
    ws = st.workspace
    att = st.attention
    sm = st.self_model
    sm_seen = len(getattr(sm, "_seen", {}) or {})
    sm_obs = int(getattr(sm, "observations", 0))
    sm_hits = int(getattr(sm, "hits", 0))
    sm_scored = int(getattr(sm, "scored", 0))
    sm_acc = (sm_hits / sm_obs) if sm_obs else 0.0
    sm_chance = 1.0 / max(sm_seen, 1)
    sm_bits = (float(sm.nll_bits) / sm_scored) if sm_scored else 0.0
    sm_chance_bits = math.log2(max(sm_seen, 1)) if sm_seen > 1 else 0.0
    predictive_learning = bool(sm_obs >= 64 and sm_acc > sm_chance
                               and sm_scored > 0 and sm_bits < sm_chance_bits)
    wisdom_probe = read_json("data/exp/wisdom_probe.json", {})
    semantic_verdict = (wisdom_probe.get("semantic_equivalence", {}) or {}).get("verdict")
    generalization_verdict = (wisdom_probe.get("generalization", {}) or {}).get("verdict")
    judgment_verdict = (wisdom_probe.get("consequence_judgment", {}) or {}).get("verdict")
    rest_mean = float(np.mean([st.rest.value(i) for i in range(len(attrs))])) if attrs else 0.0

    # 功能：P4 心跳/闸状态/输出
    p4_hb = Path("data/logs/P4.heartbeat")
    p4_log = Path("data/logs/P4.log")
    p4_src = p4_hb if p4_hb.exists() else p4_log
    p4_age = (datetime.now(timezone.utc) - datetime.fromtimestamp(
        p4_src.stat().st_mtime, timezone.utc)).total_seconds() if p4_src.exists() else None
    gate_state = read_json("data/state/l6_gate.json", {})
    gate_boot = read_json("data/logs/P4.boot.json", {})
    intents_path = Path("data/state/l6_intents.jsonl")
    try:
        intents_lines = sum(1 for _ in intents_path.open(encoding="utf-8"))
    except OSError:
        intents_lines = 0
    out_files = sorted(Path("data/output").glob("utterances-*.jsonl")) if Path("data/output").exists() else []
    out_lines = 0
    out_age_s = None
    if out_files:
        latest = out_files[-1]
        out_age_s = (datetime.now(timezone.utc) - datetime.fromtimestamp(
            latest.stat().st_mtime, timezone.utc)).total_seconds()
        try:
            out_lines = sum(1 for _ in latest.open(encoding="utf-8"))
        except OSError:
            pass

    pre_steps = int(gap[0][1].get("stream_steps", 0)) if gap else None
    post_steps = int(gap[1][1].get("stream_steps", 0)) if gap else None
    gap_s = round(gap[2], 1) if gap else None

    report = {
        "reboot_gap_s": gap_s,
        "epoch": epoch.get("epoch"),
        "epoch_holder": epoch.get("holder"),
        "stage": stage.get("current"),
        "steps_pre": pre_steps,
        "steps_post": post_steps,
        "steps_now": int(st._step_count),
        "existence": {
            "epoch_after_105": (epoch.get("epoch") or 0) >= 106,
            "archive_loads": True,
            "steps_resumed": pre_steps is not None and int(st._step_count) >= pre_steps,
            "gap_recorded": gap is not None,
            "own_continuity_boots": cont.get("boots"),
            "own_last_gap_s": cont.get("last_gap_s"),
        },
        "life": {
            "stage_persisted": stage.get("current") is not None,
            "energy": round(float(getattr(st, "energy", 1.0)), 5),
            "metabolism_enabled": bool(getattr(st, "use_metabolism", False)),
            "rest_mean": round(rest_mean, 4),
            "self_maintaining_evidence": bool(rest_mean > 0),
        },
        "consciousness": {
            "workspace_ignitions": int(ws.total_ignitions),
            "workspace_history": len(ws.history),
            "attention_observations": int(att.observations),
            "self_model_states": len(getattr(sm, "_seen", {}) or {}),
            "self_model_transitions": len(getattr(sm, "_counts", {}) or {}),
        },
        "wisdom": {
            "regions": len(attrs),
            "graph_edges": len(st.graph),
            "identity_core": core_n,
            "recall_available": hasattr(st, "recaller"),
            "self_model_observations": sm_obs,
            "self_model_hits": sm_hits,
            "self_model_accuracy": round(sm_acc, 4),
            "self_model_chance": round(sm_chance, 4),
            "self_model_nll_bits": round(sm_bits, 4),
            "self_model_chance_bits": round(sm_chance_bits, 4),
            "predictive_learning": predictive_learning,
            "semantic_equivalence": semantic_verdict,
            "generalization": generalization_verdict,
            "understanding_evidence": semantic_verdict,
            "judgment_evidence": judgment_verdict,
            "wisdom_probe": "data/exp/wisdom_probe.json",
            "action_counts": {str(k): int(v) for k, v in
                              (getattr(st, "action_counts", {}) or {}).items()},
        },
        "function": {
            "p4_log_age_s": None if p4_age is None else round(p4_age, 1),
            "p4_online_hint": p4_age is not None and p4_age < 3600,
            "gate_state_saved": bool(gate_state),
            "gate_restored_on_boot": bool(gate_boot.get("gate_restored")),
            "intent_lines": intents_lines,
            "utterance_file_age_s": None if out_age_s is None else round(out_age_s, 1),
            "utterances_lines": out_lines,
            "speech_continuous": out_age_s is not None and out_age_s < 86400,
        },
    }
    # verdicts
    report["verdict_existence"] = all(report["existence"][k] for k in (
        "epoch_after_105", "archive_loads", "steps_resumed", "gap_recorded"))
    report["verdict_life"] = report["life"]["stage_persisted"] and report["life"]["self_maintaining_evidence"]
    report["verdict_consciousness"] = (report["consciousness"]["workspace_history"] > 0
                                      and report["consciousness"]["attention_observations"] > 0
                                      and report["consciousness"]["self_model_states"] > 0)
    report["verdict_wisdom_structural"] = (report["wisdom"]["regions"] > 0
                                           and report["wisdom"]["graph_edges"] > 0)
    report["verdict_wisdom_learning"] = report["wisdom"]["predictive_learning"]
    # 理解/判断要可证伪测试通过才算；现在是 not_established。
    report["verdict_wisdom_understanding"] = (semantic_verdict == "established")
    report["verdict_wisdom_judgment"] = (judgment_verdict == "established")
    report["verdict_wisdom"] = (report["verdict_wisdom_structural"]
                                and report["verdict_wisdom_learning"]
                                and report["verdict_wisdom_understanding"]
                                and report["verdict_wisdom_judgment"])
    # 功能：在线 + 闸状态连续（静音不算断，没输出才算部分）
    report["verdict_function_online"] = (report["function"]["p4_online_hint"]
                                         and report["function"]["gate_state_saved"]
                                         and report["function"]["gate_restored_on_boot"])
    report["verdict_function_speech"] = report["function"]["speech_continuous"]

    dest = Path("data/exp/five_layer_continuity.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("== 五层连续性审计 ==")
    for k, v in report.items():
        print(f"  {k}: {v}")
    print(f"  明细: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

