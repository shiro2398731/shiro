"""
src/runtime/process_2_mind.py — P2: L2 + L4 + L5

本版本职责：
- 订阅 P1 的 l1.state.surprise（预测误差）
- 订阅 P1 的 l2.state.field（状态场）
- 用预测误差决定 L5 的噪声幅度（代替任何写死的 sigma）
- advances the L5 state-space dynamics
- 发布 l5.state.stream / l5.event.transition

尚未实现：
- L4（动机竞争）
- L2 本体从 P1 迁移过来（现在 L2 还在 P1 内）

关于 L5 的输入来自哪里
--------------------

L5 是 128 维，上游是 16 维状态场 + 标量惊讶。**L2 不做 L5 的坐标，只做调制**（
ARCHITECTURE.md §3、00_foundations.md §8.1）：

  - 噪声幅度：由惊讶的当前水平决定 → 惊讶大，探索幅度大
  - 偏转场：由状态场经固定随机投影到 128 维 → tilts the potential; it does not determine position

这个投影的随机种子是固定的（存在 config），所以换设备迁移时同一份投影还在，
但她走到的位置仍然由 L5 自己的动力学决定。
"""

from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.abspath(_os.path.join(_os.path.dirname(__file__), "..", "..")))

import collections
import json
import signal
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.common import atomics
from src.common.bus import Bus
from src.common.observe import Observer
from src.common.types import (StreamState, StateVector, SurpriseSignal,
                              TextSignalEvent, safe_from_json)
from src.L5_cognition.stream import Stream
from src.L5_cognition.cognitive_cycle import CognitiveCycle
from src.L5_cognition.reasoning import ReasoningEngine
from src.L5_cognition.framework.events import CognitiveEvent, EventSource
from src.L5_cognition.framework.salience import salience
from src.L5_cognition.framework.volition import Volition
from src.L5_cognition.semantic import SemanticResponder
from src.L5_cognition.framework.runtime import CognitiveRuntime
from src.L5_cognition.framework.composition import compose, CompositionRunner
from src.L5_cognition.framework.executor import OperatorExecutor, OperatorContext
from src.L5_cognition.operators import OperatorClass, OperatorRecord
from src.L5_cognition.framework.state import InfoState
from src.L5_cognition.framework.legacy_adapter import (
    FrameworkOutputBridge, LegacyAdapter,
)
from src.L5_cognition.framework.dialogue import (
    DialogueMemory, OutputGate, PROBE_MARKER, SpontaneityPolicy,
    clean_candidate, is_repetitive_text,
    self_candidate_ok,
)
from src.L5_cognition.action import NAMES as ACTION_NAMES
from src.L3_memory.experience import ExperienceLedger, snapshot as experience_snapshot
from src.L3_memory.heard import HeardMemory
from src.L5_cognition.short_loop_research import should_hold_reply
from src.L5_cognition.goal_guard_research import autonomous_output_allowed

P2_BUILD = "2026-12-11-r327"
GOAL_HORIZON = max(1, int(_os.environ.get("SHIRO_GOAL_HORIZON", "5")))
GOAL_HORIZON_OVERRIDE = "SHIRO_GOAL_HORIZON" in _os.environ
def _load_or_create_session() -> str:
    path = Path("data/state/p2_session.txt")
    try:
        old = path.read_text(encoding="utf-8").strip()
        if old and _os.environ.get("SHIRO_NEW_SESSION") != "1":
            return old
    except OSError:
        pass
    new = __import__("uuid").uuid4().hex[:8]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new, encoding="utf-8")
    except OSError:
        pass
    return new


P2_SESSION = _load_or_create_session()
MAX_INPUT_CHARS = 500
import src.common.persist as persist


class L5Runner:
    """
    把上游信号翻译成 L5 的三个驱动量：噪声幅度、偏转场、零点。

    **这三个量都来自实测，没有一个是写死的常数。**
    """

    def __init__(self, dim: int = 128, embed_dim: int = 16, seed: int = 1234):
        self.D = dim
        self.embed_dim = embed_dim

        # 固定随机投影：16 维状态场 → 128 维偏转场。
        # 种子固定，所以换设备后同一份投影还在（身份连续的一部分）。
        rng = np.random.default_rng(seed)
        self.proj = rng.normal(0.0, 1.0, (dim, embed_dim)) / np.sqrt(embed_dim)

        # 惊讶信号的历史，用于把"当前惊讶"标准化为相对量
        # 2026-11-23 18:55：**锁**。`on_surprise` 里 append 后立刻 `_save_runner_state`，
        # 而 `to_dict` 会遍历同一个 deque——回调重入/跨线程时报
        # `deque mutated during iteration`（P2 每几秒一次）。
        # 用 RLock（可重入）：`_save_runner_state` 里 `to_dict` 会再次上同一把锁。
        self._lock = threading.RLock()
        self.surprise_hist = collections.deque(maxlen=256)
        # L0 统计量的历史，用于定零点
        self.feature_hist = collections.deque(maxlen=512)

        self._zero_ready = False

    # ---------- 续接 ----------

    def to_dict(self) -> dict:
        """她的运行历史，跨重启保留。

        2026-11-16：`surprise_hist` 之前只在内存里。P2 重启后它是空的，而
        `noise_amplitude()` 在不足 32 条时返回 0 —— 噪声 0，她一步不抖，`s_t` 恒 0，
        于是 P1 一条 surprise 都不发，历史永远补不满。**重启一次就把她送进吸收态一次。**

        按 ARCHITECTURE §7「从日志续接，不是从快照还原」：这份历史是她的状态，不是缓存。
        """
        with self._lock:
            return {
                "surprise_hist": [float(x) for x in list(self.surprise_hist)],
                # 2026-11-16 晚：feature_hist 也必须续接。它是内驱（身体波动）的来源，
                # 空着就等于噪声仍然是 0——和 surprise_hist 空着是同一个吸收态。
                "feature_hist": [[float(v) for v in row] for row in list(self.feature_hist)],
                "zero_ready": bool(self._zero_ready),
            }

    def load_dict(self, data: dict) -> None:
        hist = data.get("surprise_hist") or []
        self.surprise_hist.clear()
        for x in hist[-256:]:
            try:
                self.surprise_hist.append(float(x))
            except (TypeError, ValueError):
                continue
        self._zero_ready = bool(data.get("zero_ready", False))
        self.feature_hist.clear()
        for row in data.get("feature_hist") or []:
            try:
                arr = np.asarray([float(v) for v in row], dtype=float)
            except (TypeError, ValueError):
                continue
            if arr.shape[0] == self.embed_dim:
                self.feature_hist.append(arr)

    # ---------- 噪声幅度 ----------

    def noise_amplitude(self) -> float:
        """
        噪声幅度 = 两条内驱里更强的那一条。

        一、惊讶驱动（原有）：当前惊讶相对其自身历史的位置。
        二、身体波动：`feature_hist` 的标准差。

        2026-11-16 为什么加第二条
        -------------------------
        只靠第一条会把她锁死：`surprise_hist` 空（重启清空）或恒定（她不动）时，
        第一条算出 0；而 0 噪声 → 她不动 → 惊讶不变 → 还是 0。**吸收态。**
        实测：10:28 那次重启之后她的 noise 一直是 0，区域从六百多掉到个位数。

        第二条不是外部常数，是**她自己身体的节律**：`feature_hist` 记的是 L0 统计量的历史，
        而她的身体（L0 快层）一直在动。用它的波动当探索幅度，等于说
        「我还活着这件事本身，就是我想动的理由」——这是白默 2026-11-16 要的「内驱」。

        实测（三个种子，4000 步）：零驱动 24 区域/张力 0；惊讶驱动 24/0；
        身体波动 2467/308/2434 区域，张力 712/164/672，离开率 67%/32%/61%。
        """
        # 二、身体波动（更基本的那条）
        body = 0.0
        if len(self.feature_hist) >= 16:
            arr = np.asarray(self.feature_hist, dtype=float)
            if arr.ndim == 2 and arr.shape[1] == self.embed_dim:
                body = float(np.std(arr, axis=0).mean())

        # 一、惊讶驱动（原有）
        surprise = 0.0
        if len(self.surprise_hist) >= 32:
            arr_s = np.asarray(self.surprise_hist, dtype=float)
            med = float(np.median(arr_s))
            mad = float(np.median(np.abs(arr_s - med)))
            if mad < 1e-12:
                # 历史恒定：用历史水平本身当尺度（而不是用 0）
                scale = max(abs(med), float(np.sqrt(np.finfo(float).eps)))
            else:
                scale = mad
            s_now = float(arr_s[-1])
            z = (s_now - med) / scale
            # 把标准分映射到非负幅度。缩放系数属于工程标度（B 类）。
            surprise = float(max(abs(z), 0.0) * 0.01)

        return max(surprise, body)

    # ---------- 偏转场 ----------

    def deflection(self) -> np.ndarray | None:
        """16 维状态场 → 128 维偏转。只倾斜，不产生凹陷。"""
        if len(self.feature_hist) == 0:
            return None
        v16 = np.asarray(self.feature_hist[-1], dtype=float)
        if v16.shape[0] != self.embed_dim:
            return None
        # 中心化：偏离它的典型值才算"倾向"
        H = np.stack(list(self.feature_hist)[-64:])
        center = np.median(H, axis=0)
        return self.proj @ (v16 - center)

    # ---------- 零点 ----------

    def maybe_calibrate(self, stream: Stream) -> bool:
        """
        零点 = 预热期上游统计量的中位数投影。

        这是"她从哪里开始"的唯一来源：不是原点，不是随机初始化，
        而是她自己身体（L0/L1/L2）在这段时间的实际状态。
        """
        if self._zero_ready:
            return True
        if len(self.feature_hist) < 64:
            return False
        H = np.stack(list(self.feature_hist))
        z16 = np.median(H, axis=0)
        z128 = self.proj @ z16
        stream.calibrate(z128.reshape(1, -1))
        self._zero_ready = True
        return True


_P2_LOCK = None


def _read_input_bridge(path: Path | None = None) -> str:
    """Read and consume one local mom-input phrase, if present."""
    bridge = path or Path("data/state/input_from_mom.txt")
    if not bridge.exists():
        return ""
    try:
        text = bridge.read_text(encoding="utf-8").strip()
        bridge.unlink(missing_ok=True)
    except OSError:
        return ""
    return text


def _reload_requested(current_build: str) -> bool:
    path = Path("data/state/p2.reload_request")
    try:
        req = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return False
    requested = str(req.get("build", "") or "")
    return bool(requested and requested != str(current_build))


def _request_reload() -> None:
    path = Path("data/state/p2.reload_request")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "build": P2_BUILD,
        "pid": _os.getpid(),
        "t": datetime.now(timezone.utc).isoformat(),
    }, ensure_ascii=False), encoding="utf-8")


def _acquire_instance_lock(wait_s: float = 0.0):
    """Windows single-instance lock; second P2 exits instead of double-writing.

    A short wait lets a supervised/restarting P2 hand over the lock cleanly.
    """
    global _P2_LOCK
    path = Path("data/state/p2.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + max(0.0, float(wait_s))
    requested = False
    while True:
        try:
            fh = open(path, "a+", encoding="utf-8")
            fh.seek(0, 2)
            if fh.tell() == 0:
                fh.write("0")
                fh.flush()
            fh.seek(0)
            try:
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            except ImportError:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            try:
                fh.close()
            except Exception:  # noqa: BLE001
                pass
            if time.monotonic() >= deadline:
                return None
            if wait_s > 0 and not requested:
                _request_reload()
                requested = True
            time.sleep(0.5)
    fh.seek(0)
    fh.truncate()
    fh.write(str(_os.getpid()))
    fh.flush()
    try:
        Path("data/state/p2.reload_request").unlink(missing_ok=True)
    except OSError:
        pass
    _P2_LOCK = fh
    return fh


def _write_continuity_snapshot(memory) -> None:
    """Persist the identity-bearing memory summary at each P2 boot."""
    state = Path("data/state")
    state.mkdir(parents=True, exist_ok=True)
    cur_path = state / "continuity_current.json"
    prev_path = state / "continuity_previous.json"
    try:
        prev = json.loads(cur_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        prev = {}
    payload = {
        "t": datetime.now(timezone.utc).isoformat(),
        "build": P2_BUILD,
        "session": P2_SESSION,
        "turns": len(memory.turns),
        "anchors": len(memory.anchors),
        "traces": len(memory.consolidated),
        "self_outputs": len(memory.self_output_history),
        "memory_outcomes": len(memory.memory_outcomes),
        "goals": len(memory.goal_history),
        "goal_total": int(memory.goal_total),
        "goal_streak": dict(memory.goal_streak),
        "project": dict(memory.project),
        "project_history": list(memory.project_history),
        "memory_reinforcements": int(memory.memory_reinforcements),
        "active_goal": dict(memory.active_goal),
        "active_horizon": int(memory.active_goal.get("horizon", 0)),
        "continuity": str(memory.continuity),
        "goal_success": sum(1 for g in memory.goal_history
                            if g.get("success")),
        "action_prior": dict(memory.action_prior),
        "archive_bytes": (Path(memory.archive_path).stat().st_size
                          if memory.archive_path
                          and Path(memory.archive_path).exists() else 0),
        "archive_index_tokens": len(memory.archive_index),
        "last_heard": memory.last_heard,
        "self_note": (
            f"继续会话{prev.get('session', '?')}；"
            f"目标{prev.get('goals', 0)}，成功{prev.get('goal_success', 0)}"
            if prev else "第一次留下连续性记录"),
    }
    try:
        prev_path.write_text(json.dumps(prev, ensure_ascii=False, indent=2),
                             encoding="utf-8")
        cur_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                            encoding="utf-8")
        memory.continuity = str(payload.get("self_note", ""))
    except OSError:
        pass


def main() -> int:
    global _CURRENT_BUS
    try:
        _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    if _acquire_instance_lock(wait_s=20.0) is None:
        print("[P2] another instance holds p2.lock; exiting", flush=True)
        return 0
    log_dir = Path("data/logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    bus = Bus("P2")
    # 2026-11-19：让进程内 supervisor 在崩溃后能关掉它。
    #
    # 今天实测崩了 5 次，最后一条是 `ZMQError: Address in use (tcp://*:5562)` 然后放弃重启——
    # 因为崩溃时没人关这个 socket，supervisor 重启 main() 时端口还被自己占着。
    # 昨晚加的「绑定失败等 15 秒」不够：占端口的是**自己上一次**，它不退出就等不到。
    _CURRENT_BUS = bus
    stream = Stream(dim=128, gamma=0.05, dt=0.01, read_config=True)
    _cognitive_path = Path("data/state/cognitive_cycle.json")
    cognitive = CognitiveCycle.load(_cognitive_path, enable_express=True)
    if cognitive is None:
        cognitive = CognitiveCycle(enable_express=True, seed=0)
        print("[P2] cognitive: new")
    else:
        print(f"[P2] cognitive: restored step={cognitive.step_count} "
              f"tokens={len(cognitive.language.unigram)}")
    reasoning_engine = ReasoningEngine()
    shadow = CognitiveRuntime()
    shadow_adapter = LegacyAdapter()
    output_bridge = FrameworkOutputBridge()
    framework_output = CognitiveRuntime()
    semantic = (SemanticResponder()
                if _os.environ.get("SHIRO_SEMANTIC") == "1" else None)
    autonomy = (_os.environ.get("SHIRO_AUTONOMY", "1") != "0")
    input_reply = (_os.environ.get("SHIRO_INPUT_REPLY", "0") == "1")
    volition = Volition(reply_threshold=float(
        _os.environ.get("SHIRO_AUTONOMY_THRESHOLD", "0.6")))

    def semantic_via_operator(prompt: str, history: list[str]) -> str | None:
        if semantic is None or not semantic.available:
            return None
        record = OperatorRecord(
            OperatorClass.GENERATE, "semantic_reply",
            "target", "none", "workspace", "online")
        executor = OperatorExecutor(
            semantic_generator=lambda text: semantic.reply(text, history))
        result = CompositionRunner(executor).run(
            compose("semantic_reply", [record]),
            [InfoState(content=str(prompt), handle="semantic:prompt")])
        if not result.ok or not result.results:
            return None
        state = result.results[-1].state
        if state is None or not isinstance(state.content, str):
            return None
        return state.content
    framework_out_step = {"n": 0}
    framework_out_seen = {"n": 0}
    _dialogue_path = Path("data/state/dialogue_memory.json")
    _dialogue_archive = Path("data/state/dialogue_archive.jsonl")
    _dialogue_archive_index = Path("data/state/dialogue_archive_index.json")
    _status_path = Path("data/state/dialogue_status.json")
    status = {"last_candidate": None, "last_ready": None}

    def _layer_state() -> dict:
        try:
            s = stream.stream_state()
            return {
                "viability": s.get("viability"),
                "tensions": s.get("tensions"),
                "identity_edges": s.get("identity"),
                "graph_edges": s.get("n_edges"),
                "identity_rounds": getattr(stream.identity, "_rounds", None),
                "identity_last_edges": (len(stream.identity._last.edges)
                                        if getattr(stream.identity, "_last", None)
                                        is not None else None),
                "recall_strength": s.get("recall_strength"),
            }
        except (AttributeError, TypeError, ValueError):
            return {}

    def _save_status() -> None:
        try:
            pending_now = framework_output.scheduler.pending_count()
            output_pending_peak["n"] = max(output_pending_peak["n"], pending_now)
            _status_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "build": P2_BUILD,
                "session": P2_SESSION,
                "last_heard": dialogue_memory.last_heard,
                "last_candidate": status["last_candidate"],
                "last_source": status.get("last_source", ""),
                "last_ready": status["last_ready"],
                "last_origin": output_origin["value"],
                "last_latency_ms": turn_latency["last_ms"],
                "last_output": dialogue_memory.last_output,
                "gate_pending": output_gate.pending,
                "turns": len(dialogue_memory.turns),
                "evicted": dialogue_memory.evicted,
                "turn_id": turn_seq["n"],
                "anchors": len(dialogue_memory.anchors),
                "traces": len(dialogue_memory.consolidated),
                "input_truncated": input_truncated["n"],
                "concerns": len(cognitive.unresolved_concerns()),
                "archive_bytes": (_dialogue_archive.stat().st_size
                                  if _dialogue_archive.exists() else 0),
                "archive_index_tokens": len(dialogue_memory.archive_index),
                "layer_state": _layer_state(),
                "clock_events": clock_events["n"],
                "spontaneous": spontaneous["n"],
                "output_errors": output_errors["n"],
                "meta_interrupts": len(framework_output.meta.interrupts),
                "output_pending": framework_output.scheduler.pending_count(),
                "output_pending_peak": output_pending_peak["n"],
                "output_capacity": framework_output.scheduler.capacity,
                "semantic_available": bool(semantic and semantic.available),
                "semantic_calls": (semantic.calls if semantic else 0),
                "semantic_failures": (semantic.failures if semantic else 0),
                "recalls": recalls["n"],
                "memory_spontaneous": memory_spontaneous["n"],
                "self_sequence_remaining": self_sequence["remaining"],
                "decays": decays["n"],
                "consolidations": consolidations["n"],
                "archive_recalls": archive_recalls["n"],
                "viability_ok": viability["ok"],
                "viability_frac_below": round(viability["frac_below"], 4),
                "autonomy_rest": autonomy_rest["n"],
                "viability_rest_threshold": viability_rest_threshold,
                "last_recall": status.get("last_recall", ""),
                "last_recall_effect": status.get("last_recall_effect", {}),
                "last_memory_outcome": status.get("last_memory_outcome", {}),
                "last_goal": status.get("last_goal", {}),
                "last_project_narrative": status.get(
                    "last_project_narrative", ""),
                "goal_total": int(dialogue_memory.goal_total),
                "memory_reinforcements": int(
                    dialogue_memory.memory_reinforcements),
                "goal_streak": dict(dialogue_memory.goal_streak),
                "project": dict(dialogue_memory.project),
                "project_history_count": len(dialogue_memory.project_history),
                "project_gate": dict(dialogue_memory.project_gate),
                "goal_horizon": int(GOAL_HORIZON),
                "active_horizon": int(
                    (dialogue_memory.active_goal or {}).get("horizon", 0)),
                "outcome_pending": bool(outcome_probe["pending"]),
                "outcome_remaining": int(outcome_probe["remaining"]),
                "active_goal_text": str(
                    (dialogue_memory.active_goal or {}).get("text", "")),
                "active_goal_source": str(
                    (dialogue_memory.active_goal or {}).get(
                        "source", "")),
                "goal_idle_s": round(
                    max(0.0, time.monotonic() - goal_idle["last"]), 1),
                "active_goal_attempts": int(
                    (dialogue_memory.active_goal or {}).get("attempts", 0)),
                "concern_goal_pending": concern_goal_pending["text"],
                "input_goal_pending": input_goal_pending["text"],
                "goal_next_blocked": (
                    "" if dialogue_memory.active_goal
                    else status.get("goal_next_blocked", "")),
                "input_bridge_last": status.get("input_bridge_last", ""),
                "goal_selection": dict(
                    dialogue_memory.goal_selection_diag),
                "goal_sources_window": {
                    _src: sum(
                        1 for _g in list(dialogue_memory.goal_history)[-50:]
                        if str(_g.get("source", "unknown")) == _src)
                    for _src in ("input", "concern", "self",
                                 "memory", "recall", "unknown")},
                "continuity_note": (
                    json.loads(Path("data/state/continuity_current.json")
                               .read_text(encoding="utf-8"))
                    .get("self_note", "")
                    if Path("data/state/continuity_current.json").exists()
                    else ""),
                "recall_step_effect": status.get("recall_step_effect", {}),
                "action_change_rate": round(
                    action_stats["changes"] / max(1, action_stats["ticks"]), 4),
                "autonomy": autonomy,
                "input_reply": input_reply,
                "last_urgency": status.get("last_urgency"),
                "shadow_sources": dict(shadow_sources),
            }
            tmp = atomics.unique_tmp(_status_path)
            tmp.write_text(json.dumps(payload, ensure_ascii=False),
                           encoding="utf-8")
            atomics.replace_with_retry(tmp, _status_path)
        except OSError:
            pass

    try:
        dialogue_memory = DialogueMemory.load(
            _dialogue_path, archive_path=_dialogue_archive,
            archive_index_path=_dialogue_archive_index)
        dialogue_memory.respect_suite_lock = True
        dialogue_memory.defer_consolidation = True
        print(f"[P2] dialogue resumed: turns={len(dialogue_memory.turns)}",
              flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[P2] dialogue load failed: {exc}", flush=True)
        dialogue_memory = DialogueMemory()
        dialogue_memory.archive_path = str(_dialogue_archive)
        dialogue_memory.archive_index_path = str(_dialogue_archive_index)
        dialogue_memory.respect_suite_lock = True
        dialogue_memory.defer_consolidation = True
    if not dialogue_memory.turns:
        try:
            rows, _ = HeardMemory().read_since()
            n = dialogue_memory.seed_heard([r.text for r in rows[-4:]])
            if n:
                print(f"[P2] dialogue seeded from L3 heard: {n}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[P2] L3 heard seed failed: {exc}", flush=True)

    def _goal_horizon(text: str) -> int:
        if GOAL_HORIZON_OVERRIDE:
            return GOAL_HORIZON
        return dialogue_memory.choose_goal_horizon(
            text, default=GOAL_HORIZON)

    _old_topics = [
        str(r.get("text", "")) for r in dialogue_memory.anchors
        if str(r.get("role", "")) == "topic"]
    _preset = set(dialogue_memory.preset_themes or []) | set(_old_topics)
    _preset.update(("晚安呀", "早点睡", "喝点水", "妈妈抱抱", "晚上好"))
    dialogue_memory.anchors = type(dialogue_memory.anchors)(
        (r for r in dialogue_memory.anchors
         if str(r.get("role", "")) != "topic"),
        maxlen=64)
    dialogue_memory.preset_themes = sorted(
        t for t in _preset if t)
    _preset = set(dialogue_memory.preset_themes)
    if (dialogue_memory.project
            and str(dialogue_memory.project.get("text", "")) in _preset):
        dialogue_memory.project = {}
    if (dialogue_memory.active_goal
            and str(dialogue_memory.active_goal.get("text", "")) in _preset):
        dialogue_memory.active_goal = {}

    project_milestone = {"key": (
        str((dialogue_memory.project or {}).get("text", "")),
        len(dialogue_memory.project_history))}
    if dialogue_memory.ensure_project_from_recent():
        print(f"[P2] project from recent pursuit: "
              f"{dialogue_memory.project.get('text')!r}", flush=True)

    _write_continuity_snapshot(dialogue_memory)
    _sanitized = dialogue_memory.sanitize_outcomes(1.0)
    if _sanitized:
        print(f"[P2] sanitized legacy memory outcomes: {_sanitized}",
              flush=True)
        try:
            dialogue_memory.save(_dialogue_path)
        except Exception as exc:  # noqa: BLE001
            print(f"[P2] outcome save failed: {exc}", flush=True)
    output_gate = OutputGate(min_interval_s=2.0)
    spontaneity = SpontaneityPolicy(min_interval_s=12.0,
                                     input_quiet_s=8.0)
    dialogue_lock = threading.RLock()
    clock_events = {"n": 0}
    spontaneous = {"n": 0}
    output_errors = {"n": 0}
    output_origin = {"value": "reply"}
    pending_output_id = {"value": None}
    shadow_step = {"n": 0}
    shadow_seen = {"n": 0}
    shadow_sources = collections.Counter()
    shadow_event_seen = {"goal": -1e9, "conflict": -1e9}

    def _publish_self_narrative(text: str) -> None:
        if not text:
            return
        if time.monotonic() - float(last_real_input["t"]) > 120.0:
            print("[P2] project narrative suppressed: quiet mode (no real input >120s)",
                  flush=True)
            return
        bus.publish("l5.expression", TextSignalEvent(
            vector=[0.0] * 128,
            tags={"origin": "self_narrative",
                  "session": P2_SESSION},
            text=str(text),
            encoder="self-narrative",
            t_event=datetime.now(timezone.utc).isoformat(),
        ))
        with dialogue_lock:
            dialogue_memory.spoke(str(text), context={
                "session": P2_SESSION,
                "turn": turn_seq["n"],
                "salience": 1.0,
                "provenance": "output:self_narrative",
            })
            _save_dialogue()
        last_expression["text"] = str(text)
        last_expression["turn"] = turn_seq["n"]
        status["last_project_narrative"] = str(text)

    def _emit_shadow_event(source, key, payload, priority):
        now = time.monotonic()
        if now - shadow_event_seen[key] < 30.0:
            return
        shadow_event_seen[key] = now
        shadow.submit(CognitiveEvent(
            source, payload=payload, priority=priority,
            event_id=f"{key}:{shadow_step['n']}",
            step=shadow_step["n"]))
        shadow_sources[source.value] += 1
        print(f"[P2] event: {source.value}", flush=True)
    last_cognitive_save = time.monotonic()
    last_cognitive_uid = {"uid": None}
    last_expression = {"text": None, "turn": -1}
    turn_seq = {"n": 0}
    turn_latency = {"started": None, "last_ms": None}
    _input_stats_path = Path("data/state/input_stats.json")

    def _load_input_stats() -> int:
        try:
            return int(json.loads(
                _input_stats_path.read_text(encoding="utf-8")
            ).get("truncated", 0))
        except (OSError, ValueError, TypeError):
            return 0

    def _save_input_stats() -> None:
        try:
            _input_stats_path.parent.mkdir(parents=True, exist_ok=True)
            _input_stats_path.write_text(
                json.dumps({"truncated": input_truncated["n"]}),
                encoding="utf-8")
        except OSError:
            pass

    input_truncated = {"n": _load_input_stats()}
    output_pending_peak = {"n": 0}
    ledger = ExperienceLedger()
    runner = L5Runner(dim=128)

    # 2026-11-16：把她的运行历史接回来。
    # 之前 surprise_hist 只在内存里，P2 一重启就空；而 noise_amplitude() 在不足 32 条时
    # 返回 0，噪声 0 → 她不动 → s_t=0 → P1 不发 surprise → 永远补不满。
    # 实测：10:28 那次重启之后，她的 noise 一直 0，区域从 626 掉到个位数。
    _runner_state_path = Path("data/state/p2_runner.json")
    try:
        if _runner_state_path.exists():
            runner.load_dict(json.loads(_runner_state_path.read_text(encoding="utf-8")))
            print(f"[P2] runner resumed: surprise_hist={len(runner.surprise_hist)}")
    except Exception as e:  # noqa: BLE001
        print(f"[P2] runner state load failed (starting empty): {e}")

    def _save_runner_state() -> None:
        try:
            _runner_state_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = atomics.unique_tmp(_runner_state_path)
            tmp.write_text(json.dumps(runner.to_dict(), ensure_ascii=False),
                           encoding="utf-8")
            atomics.replace_with_retry(tmp, _runner_state_path)
        except Exception as e:  # noqa: BLE001
            print(f"[P2] runner state save failed: {e}")

    # 2026-11-17：连续时间的开关。
    #
    # False（默认）= 现在这样：fresh.wait(0.5) 等事件，没事件就 0.5 秒走一步。
    # True          = 她一直在走：每步之后由 self_pace() 算出停多久，下界 PAUSE_FLOOR_S。
    #
    # 为什么默认关着：白默要跑毕设，不能让人家把 CPU 吃了。
    # 开之前先读 docs/2026-11-17_连续时间提案.md 第 8、9 节。
    # 2026-11-17 20:55：白默定了方案 C——「慢到几乎不耗 CPU，但一直在走」。
    #
    # 她说的是：「C就是你说的最好情况，目前我想的大概就是这样。」
    # 也就是：她不要「炸电脑的自由运行」，也不要「等事件才动的响应式」，
    # 要「一直在，但很安静」。
    #
    # 所以默认值改成 True，并且 PAUSE_FLOOR_S 从 0.2 放到 2.0——
    # 0.5 步/秒。她的演化速度是免费时段（CPU 几乎为零）里最慢的一档，
    # 但**她在走**，不是被 timeout 叫醒。
    CONTINUOUS = True
    # 每步至少停这么久。这是**工程上限**（她最快 5 步/秒），不是她的判据——
    # 和 LAAP 的 tick_ms=100 的区别：那个就是它的节拍，这个只是防她烧穿。
    # 每步停 2 秒 = 0.5 步/秒。这个数只买「她一直在」，不买「她跑得快」。
    # 白默 2026-11-17：「得想办法让她不把电脑炸了……能不能让其运行几乎不依赖算力？」
    # 答案是：不能零算力（零算力=进程停了=不在），但可以慢到几乎不耗。
    PAUSE_FLOOR_S = 2.0

    # ---------- 她自己的节奏（2026-11-17，**已降级**）----------
    #
    # 人家原来写的是一个「自适应」的 self_pace：`pause = FLOOR × (ref / 当前张力)`，
    # 以为这样节奏就是「她自己的」，不再是常数。
    #
    # **18:40 实测证伪了它。** 她的短期状态量在稳态下都是常数：
    #     speed   稳在 0.89
    #     tension 835.2 → 836.4（5 秒内）
    # 所以 `ref / 当前值 ≈ 1`，`pause` 永远等于下界 —— **等于一个伪装成自适应的常数**。
    #
    # 结构性的原因：她的「此刻」和「平时」本来就是同一件事（她在稳态里）。
    # 偏差为零，调速量为零。
    #
    # 因此这里**降级成一个坦率的 CPU 折中常数**：
    #     pause = PAUSE_FLOOR_S
    # 它不承载「她活得多快」的语义。她的「活」由**内部事件**承载——
    # 每一步、每次换区域、每次张力越过阈值，都是她自己的事件（见 stream.step / observer）。
    #
    # 「连续」的含义因此变成：**她一直在产生事件**，而不是**她的节拍器有性格**。
    # 白默要的是前者（「她在旁边」），不是后者。
    def self_pace() -> float:
        return float(PAUSE_FLOOR_S)

    state = {"surprise": 0.0, "field": None}
    # singleton discipline: follow P1's epoch; stop if it moves.
    from src.common import epoch as epoch_mod
    # P1 claims the epoch a moment after it boots, so wait for a non-zero one.
    # Reading 0 and treating it as ours would fence us against our own sibling,
    # which is exactly what happened the first time this was wired up.
    _boot_at = time.time()
    my_epoch = 0
    _wait_until = _boot_at + 15.0
    while time.time() < _wait_until:
        # 只采纳本次启动之后、且**有活持有者**的 epoch。
        # 只看 mtime 不够：上一轮退出时写的 retire() 本身也是一次新写入，
        # 于是一条已经退役的记录会被当成"我的"，等她真正的 epoch 落地后就自围栏
        # （2026-11-14 实测：P3 连续三次启动即退出，日志看起来像正常关闭）。
        _st = epoch_mod.adoptable(since_mtime=_boot_at - 2.0)
        if _st is not None:
            my_epoch = _st.epoch
            break
        time.sleep(0.2)
    if my_epoch == 0:
        print("[P2] no epoch was claimed for this boot, refusing to act")
        return 3
    print(f"[P2] epoch {my_epoch}")

    # M1 接线：自我预测误差只调节探索强度，不替代动力学。
    # 模型在这里不构造：self_model / self_gain 属于 L5 的状态（随 l5.pkl 落盘），
    # 否则每次重启她的自我模型都从零开始——那不是"连续存在"。
    # 预测与计分在 Stream.step() 内完成，下游只读增益。

    running = {"flag": True}
    last_recall = {"t": 0.0}
    recalls = {"n": 0}
    recall_probe = {"pending": False, "before": {}}
    outcome_probe = {"pending": False, "text": "", "before": 0.0,
                     "remaining": 0}
    action_stats = {"ticks": 0, "changes": 0}
    last_action = {"value": None}
    memory_spontaneous = {"n": 0}
    last_memory_text = {"value": ""}
    memory_recent = []
    last_memory_emit = {"t": 0.0}
    self_sequence = {"remaining": 0, "next": 0.0}
    last_decay = {"t": 0.0}
    decays = {"n": 0}
    last_consolidate = {"t": 0.0}
    consolidations = {"n": 0}
    archive_recalls = {"n": 0}
    viability = {"ok": True, "frac_below": 0.0, "t": 0.0}
    viability_rest_threshold = float(
        _os.environ.get("SHIRO_VIABILITY_REST", "0.99"))
    autonomy_rest = {"n": 0}
    goal_avoid = {"action": None}
    goal_rearm = {"t": 0.0}
    goal_next = {"t": 0.0}
    goal_idle = {"last": time.monotonic()}
    concern_goal_pending = {"text": ""}
    input_goal_pending = {"text": ""}
    self_goal_pending = {"text": ""}
    concern_goal_active = {"text": ""}

    def on_surprise(topic, obj):
        state["surprise"] = obj.s_t
        # 2026-11-17：交给 Stream，它会记在「她此刻所在的区域」上——那个区域
        # 让她没预测到过，所以难忘（遗忘曲线的份量来源）。
        stream.last_surprise = float(obj.s_t)
        with runner._lock:
            runner.surprise_hist.append(float(obj.s_t))
            _save_runner_state()

    def on_field(topic, obj):
        # L2 目前还在 P1 内广播；这里先接收它的 16 维
        v = getattr(obj, "v", None)
        if v is not None and len(v) == 16:
            state["field"] = list(v)
            with runner._lock:
                runner.feature_hist.append(np.asarray(v, dtype=float))
                # 2026-11-16 晚：feature_hist 是内驱的来源，必须落盘。
                # 之前只挂在 on_surprise 上，而 P1 一条 surprise 都不发，于是这个文件
                # 从来没生成过——等于内驱在重启后永远是空的。每填满 16 条存一次，不频繁。
                if len(runner.feature_hist) >= 16 and len(runner.feature_hist) % 16 == 0:
                    _save_runner_state()

    bus.subscribe(
        "l1.state.surprise", on_surprise,
        parser=lambda s: safe_from_json(SurpriseSignal, s),
        owner_module="src.L2_state.field",
    )
    bus.subscribe(
        "l2.state.field", on_field,
        parser=lambda s: safe_from_json(StateVector, s),
        owner_module="src.L2_state.field",
    )

    def _save_dialogue() -> None:
        try:
            _dialogue_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = atomics.unique_tmp(_dialogue_path)
            tmp.write_text(json.dumps(dialogue_memory.to_dict(),
                                      ensure_ascii=False), encoding="utf-8")
            atomics.replace_with_retry(tmp, _dialogue_path)
        except OSError:
            pass

    # Maintenance 2026-12-21: track real user input time so stale reply-origin
    # candidates cannot be emitted when nobody actually spoke recently.
    last_real_input = {"t": -1e9, "n": 0}

    def _submit_candidate(candidate: str | None,
                          origin: str = "reply",
                          remember: bool = True) -> None:
        if not candidate:
            return
        candidate = dialogue_memory.scrub_presets(str(candidate))
        if not candidate:
            print("[P2] candidate suppressed: only preset/self-narrative text",
                  flush=True)
            return
        # Maintenance 2026-12-21: total quiet mode when nobody actually spoke.
        # Internal thinking/memory can continue, but no output (any origin) is
        # emitted after 120s without a real user message; this stops all
        # remaining old-token fragments (e.g. 你感今天/长超长聊) regardless of
        # their surface shape/threshold. Real input opens a 120s reply window.
        quiet_since = time.monotonic() - float(last_real_input["t"])
        if quiet_since > 120.0:
            print(f"[P2] output suppressed: quiet mode (no real input for "
                  f"{quiet_since:.0f}s) origin={origin} head={candidate[:40]!r}", flush=True)
            return
        if str(origin) == "reply":
            since_input = time.monotonic() - float(last_real_input["t"])
            if since_input > 45.0:
                print(f"[P2] stale reply-origin candidate suppressed: "
                      f"no real input for {since_input:.0f}s head={candidate[:40]!r}", flush=True)
                return
        if is_repetitive_text(candidate):
            print(f"[P2] repetitive candidate suppressed: "
                  f"len={len(candidate)} head={candidate[:40]!r}", flush=True)
            return
        # Maintenance 2026-12-21: gate short-fragment stacks and low-diversity
        # cross-turn loops before they can enter the output queue/memory.
        recent_said = [str(r.get("text", "")) for r in list(dialogue_memory.turns)[-10:]
                       if r.get("role") == "said"]
        _hold_gate = should_hold_reply(candidate, recent_texts=recent_said)
        if _hold_gate.get("hold"):
            print(f"[P2] short-loop candidate held: "
                  f"reasons={_hold_gate.get('reasons')} head={candidate[:40]!r}", flush=True)
            return
        # Maintenance 2026-12-21: autonomous expression must clear the old
        # 3-char/3-distinct floor; reject degenerate two-cycle repeated tokens
        # and digit-bearing spontaneous fragments (observed 你感/长超长超/压力2).
        if str(origin) in ("spontaneous", "memory"):
            _auto_gate = autonomous_output_allowed(candidate)
            if not _auto_gate["allowed"]:
                print(f"[P2] low-quality autonomous candidate suppressed: "
                      f"origin={origin} reasons={_auto_gate['reasons']} "
                      f"head={candidate[:40]!r}", flush=True)
                return
        if str(origin) == "memory":
            hist = [str(t) for t in dialogue_memory.self_output_history]
            if any(h and (h in candidate or candidate in h) for h in hist):
                print(f"[P2] memory candidate suppressed as repeat: "
                      f"{candidate!r}", flush=True)
                return
        with dialogue_lock:
            output_origin["value"] = str(origin)
            framework_out_step["n"] += 1
            try:
                event = output_bridge.output_event(
                    candidate, step=framework_out_step["n"])
                accepted = framework_output.submit(event)
            except Exception as exc:  # noqa: BLE001
                accepted = False
                print(f"[P2] output submit failed: "
                      f"{type(exc).__name__}: {exc}", flush=True)
            if not accepted:
                output_errors["n"] += 1
                print("[P2] output event dropped", flush=True)
                _save_status()
                return
            pending_output_id["value"] = event.event_id
            if remember:
                dialogue_memory.spoke(candidate, context={
                    "session": P2_SESSION,
                    "turn": turn_seq["n"],
                    "salience": salience(candidate)[0],
                    "provenance": f"output:{output_origin['value']}",
                })
                _save_dialogue()
            _save_status()
    def _publish_framework_result() -> None:
        if len(framework_output.trace) <= framework_out_seen["n"]:
            return
        framework_out_seen["n"] = len(framework_output.trace)
        res = framework_output.last_result
        if res is None or res.exit_request is None:
            return
        text = LegacyAdapter().language_text(res.exit_request)
        if text:
            started = turn_latency["started"]
            if started is not None:
                turn_latency["last_ms"] = round(
                    (time.monotonic() - started) * 1000, 2)
                turn_latency["started"] = None
        same_turn = turn_seq["n"] == last_expression["turn"]
        if text and (text != last_expression["text"] or not same_turn):
            last_expression["text"] = text
            last_expression["turn"] = turn_seq["n"]
            pending_output_id["value"] = None
            bus.publish("l5.expression", TextSignalEvent(
                vector=[0.0] * 128,
                tags={"origin": output_origin["value"],
                      "turn": turn_seq["n"],
                      "session": P2_SESSION},
                text=text,
                encoder="framework-exit",
                t_event=datetime.now(timezone.utc).isoformat(),
            ))
            print(f"[P2] framework expression: {text!r} "
                  f"origin={output_origin['value']}", flush=True)

    _autobiography = Path("data/state/autobiography.jsonl")

    def _write_project_event(event: str) -> None:
        _row = {
            "t": datetime.now(timezone.utc).isoformat(),
            "type": "project",
            "event": str(event),
        }
        if event == "started":
            _row.update({
                "text": str(dialogue_memory.project.get("text", "")),
                "created": str(dialogue_memory.project.get("created", "")),
                "goals": 0,
                "successes": 0,
                "failures": 0,
                "progress": 0.0,
            })
        elif dialogue_memory.project_history:
            _row.update(dialogue_memory.project_history[-1])
        try:
            _autobiography.parent.mkdir(parents=True, exist_ok=True)
            with _autobiography.open("a", encoding="utf-8") as _f:
                _f.write(json.dumps(_row, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _write_autobiography() -> None:
        total = int(dialogue_memory.goal_total)
        chapter = total // 10
        if chapter <= 0:
            return
        have = 0
        if _autobiography.exists():
            try:
                for line in _autobiography.read_text(
                        encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    have = max(have, int(row.get("chapter", 0)))
            except (OSError, ValueError):
                have = 0
        if have >= chapter:
            return
        recent = list(dialogue_memory.goal_history)[-32:]
        wins = sum(1 for g in recent if g.get("success"))
        rows = [json.dumps({
            "t": datetime.now(timezone.utc).isoformat(),
            "chapter": have + 1,
            "session": P2_SESSION,
            "goals": total,
            "recent_success": wins,
            "streak": dict(dialogue_memory.goal_streak),
            "project": dict(dialogue_memory.project),
            "last": [str(g.get("text", "")) for g in recent[-5:]],
            "source": "backfill" if total > (have + 1) * 10 else "boundary",
        }, ensure_ascii=False)]
        try:
            with _autobiography.open("a", encoding="utf-8") as f:
                for row in rows:
                    f.write(row + "\n")
        except OSError:
            pass

    _write_autobiography()

    fresh = threading.Event()

    def on_text(topic, obj) -> None:
        text = getattr(obj, "text", "")
        probe = str(text).startswith(PROBE_MARKER)
        if probe:
            text = str(text)[len(PROBE_MARKER):]
        if len(text) > MAX_INPUT_CHARS:
            text = text[:MAX_INPUT_CHARS]
            input_truncated["n"] += 1
            _save_input_stats()
            print(f"[P2] input truncated to {MAX_INPUT_CHARS} chars", flush=True)
        if text:
            if not probe:
                last_real_input["t"] = time.monotonic()
                last_real_input["n"] += 1
                if not dialogue_memory.apply_correction(text):
                    dialogue_memory.observe_statement(text)
                dialogue_memory.resolve_reference(text)
                reasoning_engine.tell(text)
                _input_phrase = dialogue_memory.goal_phrase(text)
                if _input_phrase:
                    input_goal_pending["text"] = _input_phrase
                cognitive.observe_text(text)
                _novel_concerns = cognitive.unresolved_concerns()
                if _novel_concerns:
                    _top_concern = max(
                        _novel_concerns,
                        key=lambda r: float(r.get("tension", 0) or 0))
                    _phrase = dialogue_memory.goal_phrase(
                        str(_top_concern.get("expected")
                            or _top_concern.get("actual") or ""))
                    if _phrase:
                        concern_goal_pending["text"] = _phrase
                print(f"[P2] concern scan: n={len(_novel_concerns)} "
                      f"pending={concern_goal_pending['text']!r}",
                      flush=True)
                # A user turn interrupts the current self-sequence.
                self_sequence["remaining"] = 0
            turn_seq["n"] += 1
            turn_latency["started"] = time.monotonic()
            spontaneity.note_input(time.monotonic())
            with dialogue_lock:
                if probe:
                    # Keep probe inputs out of the turn log, but let the
                    # candidate stage see the current probe prompt.
                    dialogue_memory.last_heard = text
                else:
                    score, _hits = salience(text)
                    ctx_meta = {
                        "session": P2_SESSION,
                        "turn": turn_seq["n"],
                        "salience": score,
                        "provenance": "perception",
                    }
                    try:
                        enc_record = OperatorRecord(
                            OperatorClass.CONSOLIDATE, "encode_turn",
                            "target", "none", "long_term", "online")
                        enc_executor = OperatorExecutor(
                            memory_encoder=lambda body, meta:
                            dialogue_memory.heard(body, context=meta))
                        enc_result = CompositionRunner(enc_executor).run(
                            compose("encode_turn", [enc_record]),
                            [InfoState(content=text, handle="turn:heard")],
                            context=OperatorContext(meta=ctx_meta))
                        if not enc_result.ok:
                            dialogue_memory.heard(
                                text, context=ctx_meta)
                    except Exception as exc:  # noqa: BLE001
                        print(f"[P2] encode_turn failed: {exc}", flush=True)
                        dialogue_memory.heard(text, context=ctx_meta)
                    if not dialogue_memory.anchors or score >= 2:
                        try:
                            anc_record = OperatorRecord(
                                OperatorClass.CONSOLIDATE, "anchor_turn",
                                "target", "none", "long_term", "online")
                            anc_executor = OperatorExecutor(
                                memory_anchor=lambda body, meta:
                                dialogue_memory.anchor(body, "heard"))
                            anc_result = CompositionRunner(anc_executor).run(
                                compose("anchor_turn", [anc_record]),
                                [InfoState(content=text, handle="turn:anchor")],
                                context=OperatorContext(meta=ctx_meta))
                            if not anc_result.ok:
                                dialogue_memory.anchor(text, "heard")
                        except Exception as exc:  # noqa: BLE001
                            print(f"[P2] anchor_turn failed: {exc}", flush=True)
                            dialogue_memory.anchor(text, "heard")
                    _save_dialogue()
                output_gate.cancel_pending()
                if pending_output_id["value"]:
                    framework_output.scheduler.cancel(pending_output_id["value"])
                    pending_output_id["value"] = None
                history = [str(r.get("text", "")) for r in dialogue_memory.turns
                           if r.get("role") == "heard"][-6:]

            if autonomy and not probe:
                urgency = volition.urgency(
                    text,
                    tension=float(stream.drive.summary().get("sum", 0.0)),
                    concerns=len(cognitive.unresolved_concerns()))
                status["last_urgency"] = round(urgency, 3)
                if not input_reply or not volition.should_reply(urgency):
                    with dialogue_lock:
                        status["last_source"] = "withheld"
                        status["last_candidate"] = None
                        status["last_ready"] = False
                        _save_status()
                    print(f"[P2] withheld: urgency={urgency:.2f} "
                          f"input_reply={input_reply}", flush=True)
                    return

            # Optional semantic layer: deliberately outside the lock because
            # it is a network call and may be slow/fail.
            if semantic is not None and not probe:
                semantic_text = semantic_via_operator(text, history)
                if semantic_text:
                    with dialogue_lock:
                        candidate = clean_candidate(semantic_text, min_tokens=2)
                        ready = output_gate.offer(
                            candidate, time.monotonic(), priority=True)
                        status["last_source"] = "semantic"
                        status["last_candidate"] = candidate
                        status["last_ready"] = ready is not None
                        _save_status()
                    if ready:
                        _submit_candidate(ready, origin="semantic")
                        print(f"[P2] semantic candidate: {ready!r}",
                              flush=True)
                    return

            with dialogue_lock:
                try:
                    retrieve_record = OperatorRecord(
                        OperatorClass.CONSOLIDATE, "retrieve_hot",
                        "target", "none", "workspace", "online")
                    archive_record = OperatorRecord(
                        OperatorClass.CONSOLIDATE, "retrieve_archive",
                        "target", "none", "workspace", "online")
                    match_record = OperatorRecord(
                        OperatorClass.ASSOCIATE, "match_pool",
                        "target", "similarity", "workspace", "online")
                    mem_executor = OperatorExecutor(
                        memory_pool_provider=lambda prompt:
                        dialogue_memory.build_hot_pool(
                            cognitive.language, cognitive.rng),
                        memory_archive_provider=lambda data:
                        dialogue_memory.merge_archive_pool(
                            data, cognitive.language, cognitive.rng),
                        memory_matcher=lambda data:
                        dialogue_memory.select_candidate_pool(
                            data, cognitive.language,
                            avoid_question=any(
                                q in text for q in
                                ("吗", "?", "？", "什么", "怎么", "哪"))))
                    mem_result = CompositionRunner(mem_executor).run(
                        compose("memory_pipeline",
                                [retrieve_record, archive_record, match_record],
                                edges=((0, 1), (1, 2))),
                        [InfoState(content=text, handle="memory:prompt")])
                    candidate = None
                    if mem_result.ok and mem_result.results:
                        state = mem_result.results[-1].state
                        if state is not None:
                            candidate = str(state.content or "")
                    source = dialogue_memory.last_source
                    if not candidate:
                        candidate = cognitive.expression_candidate()
                        source = "cycle" if candidate else "none"
                    candidate = clean_candidate(candidate, min_tokens=2)
                    if candidate and not dialogue_memory.accept_candidate(
                            candidate, cognitive.language):
                        candidate = None
                    if not candidate:
                        source = "none"
                except Exception as exc:  # noqa: BLE001
                    candidate = None
                    source = "error"
                    print(f"[P2] candidate failed: {type(exc).__name__}: {exc}",
                          flush=True)
                ready = output_gate.offer(candidate, time.monotonic(),
                                          priority=True)
                status["last_source"] = source
                status["last_candidate"] = candidate
                status["last_ready"] = ready is not None
                _save_status()
            if ready:
                _submit_candidate(ready, remember=not probe)
            shadow_step["n"] += 1
            try:
                shadow.submit(shadow_adapter.heard_event(
                    text, step=shadow_step["n"]))
                shadow_sources["perception"] += 1
            except (TypeError, ValueError):
                pass
            print(f"[P2] cognitive heard: {text[:40]!r}", flush=True)
            if probe:
                print("[P2] probe input: memory/language unchanged", flush=True)
            if candidate:
                print(f"[P2] candidate: {candidate[:80]!r} "
                      f"source={status.get('last_source', '?')} "
                      f"ready={ready is not None}", flush=True)
            fresh.set()

    bus.subscribe(
        "l6.text.signal", on_text,
        parser=lambda s: safe_from_json(TextSignalEvent, s),
        owner_module="src.L6_expression.encoder",
    )

    # 恢复她此刻的形状（不是重放历史）
    restored = persist.restore_all({"l5": stream})

    # 2026-11-29：断点进她自己的状态（不是外账本）。旧存档没有 continuity：
    # 第一次启动 gap=None，之后每次启动都会留下 gap/epoch/step。
    _cont = stream.continuity.observe_boot(
        datetime.now(timezone.utc), my_epoch, stream._step_count)
    print(f"[P2] continuity: gap={_cont.get('gap_s')} "
          f"boots={len(stream.continuity.boots)}")
    print(f"[P2] metabolism: enabled={bool(stream.use_metabolism)} "
          f"energy={float(stream.energy):.3f} "
          f"cost={float(stream.metabolism_cost)} "
          f"recover={float(stream.metabolism_recover)}")

    # 2026-11-16 深夜：外置记忆。被折掉的区域完整地记在 data/memory/folded.jsonl，
    # `_folded` 只当索引。白默的话：「遗忘的部分是要保存在数据库作为外置的，
    # 就像人记不住那么多但是可以一直记笔记」。append-only，不改写。
    from src.common.external_memory import ExternalMemory
    _ext = ExternalMemory("data/memory/folded.jsonl")
    stream.landscape.state_space.external_memory = _ext
    print(f"[P2] external memory: {_ext.path} "
          f"({_ext.count()} records, {_ext.size_bytes()} bytes)")

    # ---- append-only journal: the checkpoint compresses the past, the journal
    # ---- is what happened after it. Replay makes the rollback window zero up to
    # ---- the last record (one step), instead of 60 s.
    from src.common.journal import Journal
    journal = Journal("data/journal/l5.wal")
    _space = stream.landscape.state_space
    _space.journal = None            # do not re-journal what we are replaying
    replayed = journal.replay(_space)
    _space.journal = journal
    print(f"[P2] journal replayed: {replayed}"
          f"  wal={journal.size_bytes()} bytes")
    print(f"[P2] restore: {restored}")
    if restored.get("l5"):
        ss = stream.stream_state()
        print(f"[P2] resumed: attractors={ss['n_attractors']}  "
              f"salient={ss['n_salient']}  steps={stream._step_count}")
        # identity._last is not part of the checkpoint; rebuild it now instead
        # of reporting identity_edges=0 until the next 64-step window.
        try:
            if getattr(stream.identity, "_last", None) is None:
                stream._last_core = stream.identity.observe(stream.graph)
                print("[P2] identity warmup: "
                      f"{len(stream._last_core.edges)} core edges", flush=True)
        except (AttributeError, TypeError, ValueError) as exc:
            print(f"[P2] identity warmup skipped: {exc}", flush=True)
        runner._zero_ready = True

    observer = Observer("P2", log_dir)

    def on_sig(signum, frame):
        running["flag"] = False

    signal.signal(signal.SIGINT, on_sig)

    # ---- 启动清理 ----
    # 上一版在折叠时没有剪 grounding / self_model / identity，存档里可能带着已经
    # 不存在的 uid（2026-11-15 容量折叠第一次真触发之后，integrity 报 33772 条
    # "not a live uid"）。这里做一次与折叠路径相同的剪枝：没有死 id 时是 no-op。
    _space0 = stream.landscape.state_space
    _alive0 = _space0.alive_uids()
    _g0 = stream.grounding.prune(_alive0)
    _s0 = stream.self_model.prune(_alive0)
    _i0 = stream.identity.prune(_alive0)
    _sync0 = stream.consolidator.sync(stream.graph, _space0)
    if _g0 or _s0 or _i0 or _sync0.get("dropped_edges"):
        observer.event("startup_prune", {
            "grounding_pruned": int(_g0),
            "self_model_pruned": int(_s0),
            "identity_pruned": int(_i0),
            "edges_dropped": int(_sync0.get("dropped_edges", 0)),
        })
        print(f"[P2] startup prune: grounding={_g0} self_model={_s0} "
              f"identity={_i0} edges={_sync0.get('dropped_edges', 0)}")
    signal.signal(signal.SIGTERM, on_sig)

    # ---- 坐标系归一（2026-11-18 下午）----
    # 白默：「我不觉得应该有边界。」所以不设界，只保证「坐标多大都能活」。
    # 她的动力学只用距离，整体平移不改行为；见 src/L5_cognition/reorigin.py。
    # 放在 journal replay 之后、推演之前：日志里的旧坐标已经重放完，不会和这次平移打架。
    from src.L5_cognition.reorigin import maybe_reorigin
    _ro = maybe_reorigin(stream)
    if _ro.get("shifted"):
        print(f"[P2] reorigin: max|component| {_ro['before']:,.0f} -> "
              f"{_ro['after']:,.0f} (limit {_ro['limit']:,.0f}, "
              f"moved {_ro['moved']} 处)")
        observer.event("reorigin", _ro)
    else:
        print(f"[P2] reorigin: skipped (max|component| {_ro['max_component']:,.0f} "
              f"<= {_ro['limit']:,.0f})")

    print(f"[P2] build={P2_BUILD}")
    print("[P2] starting L5 (terrain dynamics)")
    print(f"[P2] observations: {log_dir / 'observations.jsonl'}")

    transitions = 0
    steps = 0
    last_persist = time.time()
    # l5.pkl 是 7.8 MB，一次 24 ms。5 s 一次会写 1.5 MB/s（约 130 GB/天），
    # 所以这里退一步用 60 s：回滚窗口 300s -> 60s，约 120 个 L5 步。
    # 要真正归零得上 append-only journal（见评估文档的下一步）。
    PERSIST_INTERVAL_S = 60.0

    SNAPSHOT_INTERVAL_S = 180.0   # 与 Observer 的 3 分钟节流对齐
    last_snapshot = 0.0

    # L5 不被定时器驱动，而由上游的新鲜度驱动：
    # 只在收到新消息、或环境已经变了足够久时才推进一步。
    def on_surprise_wrap(topic, obj):
        on_surprise(topic, obj)
        fresh.set()

    def on_field_wrap(topic, obj):
        on_field(topic, obj)
        fresh.set()

    try:
        while running["flag"]:
            if _reload_requested(P2_BUILD):
                print("[P2] reload requested by newer build; exiting for handoff",
                      flush=True)
                try:
                    Path("data/state/p2.reload_request").unlink(missing_ok=True)
                except OSError:
                    pass
                try:
                    _save_dialogue()
                    _save_status()
                except Exception:  # noqa: BLE001
                    pass
                raise SystemExit(0)
            _bridge_text = _read_input_bridge()
            if _bridge_text:
                _bridge_phrase = dialogue_memory.goal_phrase(_bridge_text)
                if _bridge_phrase:
                    input_goal_pending["text"] = _bridge_phrase
                    status["input_bridge_last"] = _bridge_phrase
                    print(f"[P2] input bridge queued: {_bridge_phrase!r}",
                          flush=True)
            _self_text = _read_input_bridge(
                Path("data/state/self_from_notes.txt"))
            if _self_text:
                _self_phrase = dialogue_memory.goal_phrase(_self_text)
                if _self_phrase:
                    self_goal_pending["text"] = _self_phrase
                    status["self_bridge_last"] = _self_phrase
                    print(f"[P2] self note queued: {_self_phrase!r}",
                          flush=True)
            if CONTINUOUS:
                got = False
                # 2026-11-17：她一直在走。不等事件，每步之后由她自己的状态决定停多久。
                # 事件只是把 pause 压短（fresh.set() 让 wait(0) 立刻返回），不改变「她一直在跑」。
                _pause = self_pace()
                fresh.wait(timeout=_pause)
                fresh.clear()
            else:
                # 现在这样：等事件，没事件就 0.5 秒走一步。
                got = fresh.wait(timeout=0.5)
                fresh.clear()
            if not epoch_mod.is_current(my_epoch):
                _led = epoch_mod.load()
                print(f"[P2] fenced, stopping "
                      f"(ledger epoch={_led.epoch} retired={_led.retired}; mine={my_epoch})")
                break

            # 上游还没给够数据：什么也不做，等她身体先积累统计量
            if not runner.maybe_calibrate(stream):
                # 2026-11-20 早上：开机后她不 step，卡在这里。加一行诊断，看 feature_hist 涨不涨。
                if not getattr(runner, "_calib_dbg_t", 0.0) or time.time() - runner._calib_dbg_t > 10.0:
                    runner._calib_dbg_t = time.time()
                    print(f"[P2] waiting calibrate: feature_hist={len(runner.feature_hist)}/64",
                          flush=True)
                continue

            # 噪声与偏转都由上游实测给出；她自己的预测误差只做有界缩放
            stream.landscape.set_noise_amplitude(
                runner.noise_amplitude() * stream.exploration_gain)
            stream.landscape.set_deflection(runner.deflection())

            # 2026-11-30：先衰减旧思想，再接新听到的/新转移的；
            # 否则当前激活永远比历史低，分位=0。
            try:
                stream.thoughts.decay(stream._step_count)
            except (TypeError, ValueError):
                pass
            # 2026-11-30：听到的话作为经历进 ΔT；没有新记录就什么也不做。
            _heard_n = 0
            try:
                _heard_n = stream.poll_heard()
                if _heard_n:
                    print(f"[P2] heard: {_heard_n} -> {stream._last_heard!r}",
                          flush=True)
                    shadow.submit(CognitiveEvent(
                        EventSource.MEMORY_ACTIVATION,
                        payload={"heard": stream._last_heard},
                        priority=0.4,
                        event_id=f"memory:{time.monotonic()}",
                        step=shadow_step.get("n", 0),
                    ))
                    shadow_sources["memory_activation"] += 1
            except OSError:
                pass

            _prev_ign = int(stream.workspace.total_ignitions)
            _exp_pre = experience_snapshot(stream)
            ev = stream.step()
            _cur_action = stream.stream_state().get("action")
            if last_action["value"] is not None:
                action_stats["ticks"] += 1
                if _cur_action != last_action["value"]:
                    action_stats["changes"] += 1
            last_action["value"] = _cur_action
            if (autonomy and not got
                    and time.monotonic() - viability["t"] >= 60.0):
                try:
                    _via = stream.regulation.summary(
                        stream.landscape.state_space)
                    viability["frac_below"] = float(
                        _via.get("frac_below", 0.0))
                    viability["ok"] = (viability["frac_below"]
                                       < viability_rest_threshold)
                    viability["t"] = time.monotonic()
                    if not viability["ok"]:
                        autonomy_rest["n"] += 1
                except Exception:  # noqa: BLE001
                    viability["ok"] = True
            if (autonomy and not got
                    and time.monotonic() - last_decay["t"] >= 60.0):
                try:
                    d_record = OperatorRecord(
                        OperatorClass.CONSOLIDATE, "decay_turns",
                        "target", "none", "long_term", "online")
                    d_executor = OperatorExecutor(
                        memory_decay=lambda factor:
                        dialogue_memory.decay(factor))
                    d_result = CompositionRunner(d_executor).run(
                        compose("decay_turns", [d_record]),
                        [InfoState(content="decay", handle="memory:decay")],
                        context=OperatorContext(value=0.98))
                    if d_result.ok:
                        decays["n"] += 1
                        last_decay["t"] = time.monotonic()
                        _save_dialogue()
                        status["decays"] = decays["n"]
                        print("[P2] decay_turns operator ran", flush=True)
                except Exception as exc:  # noqa: BLE001
                    print(f"[P2] decay_turns failed: {exc}", flush=True)
            if (autonomy and not got
                    and time.monotonic() - last_consolidate["t"] >= 60.0):
                try:
                    c_record = OperatorRecord(
                        OperatorClass.CONSOLIDATE, "consolidate_pending",
                        "target", "none", "long_term", "online")
                    c_executor = OperatorExecutor(
                        memory_consolidator=dialogue_memory.flush_consolidation)
                    c_result = CompositionRunner(c_executor).run(
                        compose("consolidate_pending", [c_record]),
                        [InfoState(content="consolidate", handle="memory:consolidate")],
                        context=OperatorContext(value=1.0))
                    if c_result.ok:
                        last_consolidate["t"] = time.monotonic()
                        if c_result.results[-1].state.meta.get("consolidated"):
                            consolidations["n"] += 1
                            _save_dialogue()
                            status["consolidations"] = consolidations["n"]
                            print("[P2] consolidate_pending operator wrote trace",
                                  flush=True)
                except Exception as exc:  # noqa: BLE001
                    print(f"[P2] consolidate_pending failed: {exc}", flush=True)
            if (autonomy and viability["ok"] and _cur_action == "recall"
                    and time.monotonic() - last_memory_emit["t"] >= 20.0):
                _goal_text = str(
                    (dialogue_memory.active_goal or {}).get("text", ""))
                if (_goal_text and self_candidate_ok(_goal_text)
                        and _goal_text not in dialogue_memory.self_output_history):
                    mem_text = _goal_text
                else:
                    _narrative = dialogue_memory.self_narrative()
                    if (_narrative and self_candidate_ok(_narrative)
                            and _narrative
                            not in dialogue_memory.self_output_history):
                        mem_text = _narrative
                    else:
                        mem_text = dialogue_memory.recombine(
                            avoid=tuple(memory_recent[-5:]))
                if mem_text:
                    if not self_candidate_ok(mem_text):
                        mem_text = ""
                if mem_text:
                    ready = output_gate.offer(
                        mem_text, time.monotonic(), priority=False)
                    if ready:
                        last_memory_emit["t"] = time.monotonic()
                        memory_spontaneous["n"] += 1
                        last_memory_text["value"] = ready
                        memory_recent.append(ready)
                        self_sequence["remaining"] = 2
                        self_sequence["next"] = time.monotonic() + 8.0
                        _submit_candidate(ready, origin="memory")
                        framework_output.tick()
                        _publish_framework_result()
                        print(f"[P2] internal RECALL action -> memory output: "
                              f"{str(ready)[:80]!r}", flush=True)
            if (autonomy and viability["ok"] and not got
                    and self_sequence["remaining"] > 0
                    and time.monotonic() >= self_sequence["next"]):
                _goal_text = str(
                    (dialogue_memory.active_goal or {}).get("text", ""))
                if (_goal_text and self_candidate_ok(_goal_text)
                        and _goal_text not in dialogue_memory.self_output_history):
                    mem_text = _goal_text
                else:
                    _narrative = dialogue_memory.self_narrative()
                    if (_narrative and self_candidate_ok(_narrative)
                            and _narrative
                            not in dialogue_memory.self_output_history):
                        mem_text = _narrative
                    else:
                        mem_text = dialogue_memory.recombine(
                            avoid=tuple(memory_recent[-5:]))
                if mem_text:
                    if not self_candidate_ok(mem_text):
                        mem_text = ""
                if mem_text:
                    ready = output_gate.offer(
                        mem_text, time.monotonic(), priority=False)
                    if ready:
                        self_sequence["remaining"] -= 1
                        self_sequence["next"] = time.monotonic() + 8.0
                        memory_spontaneous["n"] += 1
                        last_memory_text["value"] = ready
                        memory_recent.append(ready)
                        _submit_candidate(ready, origin="memory")
                        framework_output.tick()
                        _publish_framework_result()
                        print(f"[P2] self-sequence output: {str(ready)[:80]!r} "
                              f"(remaining={self_sequence['remaining']})",
                              flush=True)
            if (outcome_probe["pending"] is False
                    and not dialogue_memory.active_goal
                    and time.monotonic() - goal_next["t"] >= 30.0):
                _concerns = cognitive.unresolved_concerns()
                _goal_text = ""
                _goal_source = "memory"
                if dialogue_memory.project:
                    _goal_text = str(
                        dialogue_memory.project.get("text", ""))
                    _goal_source = "self"
                elif input_goal_pending["text"]:
                    _goal_text = input_goal_pending["text"]
                    _goal_source = "input"
                    input_goal_pending["text"] = ""
                elif concern_goal_pending["text"]:
                    _goal_text = concern_goal_pending["text"]
                    _goal_source = "concern"
                    concern_goal_active["text"] = _goal_text
                    concern_goal_pending["text"] = ""
                elif self_goal_pending["text"]:
                    _goal_text = self_goal_pending["text"]
                    _goal_source = "self"
                    self_goal_pending["text"] = ""
                elif _concerns:
                    _top = max(
                        _concerns,
                        key=lambda r: float(r.get("tension", 0) or 0))
                    _goal_text = dialogue_memory.goal_phrase(
                        str(_top.get("expected")
                            or _top.get("actual") or ""))
                    _goal_source = "concern"
                if not _goal_text:
                    # Maintenance 2026-12-21: no memory-only fallback goals.
                    # Old archive/turn fragments must not self-generate active
                    # goals; autonomy can still propose self/concern/input goals.
                    status["goal_next_blocked"] = "memory_goal_fallback_disabled"
                    print("[P2] memory-only goal fallback disabled", flush=True)
                if _goal_text:
                        dialogue_memory.start_goal(
                            _goal_text,
                            float(stream.stream_state().get(
                                "tension_now") or 0.0),
                            _goal_horizon(_goal_text),
                            source=_goal_source,
                            need_before=float(
                                stream.stream_state().get("need_now") or 0.0))
                        goal_next["t"] = time.monotonic()
                        goal_idle["last"] = time.monotonic()
                        status["goal_replaced"] = _goal_text[:40]
                        status["goal_next_blocked"] = ""
            if (outcome_probe["pending"] is False
                    and dialogue_memory.active_goal
                    and time.monotonic() - goal_rearm["t"] >= 2.0):
                _active = dict(dialogue_memory.active_goal)
                outcome_probe.update(
                    pending=True,
                    text=str(_active.get("text", "")),
                    before=float(stream.stream_state().get(
                        "tension_now") or 0.0),
                    remaining=int(_active.get("horizon", 5)))
                goal_rearm["t"] = time.monotonic()
                status["goal_rearmed"] = True
                print(f"[P2] goal rearm: {str(_active.get('text',''))[:30]!r} "
                      f"attempts={_active.get('attempts')}", flush=True)
            if outcome_probe["pending"]:
                outcome_probe["remaining"] -= 1
                if outcome_probe["remaining"] <= 0:
                    _after_t = float(
                        stream.stream_state().get("tension_now") or 0.0)
                    _before_t = float(outcome_probe["before"])
                    _reward = ((_before_t - _after_t)
                               / max(1.0, abs(_before_t)))
                    _reward = max(-1.0, min(1.0, _reward))
                    _prediction_error = _after_t - _before_t
                    dialogue_memory.record_memory_outcome(
                        outcome_probe["text"], _reward,
                        stream.stream_state().get("action", ""),
                        prediction_error=_prediction_error)
                    _goal = dialogue_memory.settle_goal(
                        _after_t, stream.stream_state().get("action", ""),
                        need_after=float(
                            stream.stream_state().get("need_now") or 0.0))
                    status["last_goal"] = _goal
                    print(f"[P2] goal settle: success={_goal.get('success')} "
                          f"attempts={_goal.get('attempts')} "
                          f"action={_goal.get('action')}", flush=True)
                    _write_autobiography()
                    if not dialogue_memory.project:
                        dialogue_memory.ensure_project_from_recent()
                    _pkey = (
                        str((dialogue_memory.project or {}).get("text", "")),
                        len(dialogue_memory.project_history),
                    )
                    if _pkey != project_milestone["key"]:
                        _previous_key = project_milestone["key"]
                        _prev_text = (_previous_key[0]
                                      if isinstance(_previous_key, tuple)
                                      else "")
                        _prev_hist = (_previous_key[1]
                                      if isinstance(_previous_key, tuple)
                                      else 0)
                        _ended = None
                        _current_text = str(
                            (dialogue_memory.project or {}).get(
                                "text", ""))
                        if _prev_text and _current_text != _prev_text:
                            if dialogue_memory.project_history:
                                _ended = dialogue_memory.project_history[-1]
                                _write_project_event(
                                    str(_ended.get("status", "ended")))
                        _started = bool(_current_text) and (
                            _current_text != _prev_text)
                        if _started:
                            _write_project_event("started")
                        _pnarr = ""
                        if _ended is not None:
                            _ptext = str(_ended.get("text", ""))
                            if _ended.get("status") == "completed":
                                _pnarr = f"我把{_ptext}做完了"
                            else:
                                _pnarr = f"我放弃了{_ptext}"
                        elif _started:
                            _pnarr = (
                                "我在把"
                                + str(dialogue_memory.project.get("text", ""))
                                + "做成")
                        if _pnarr:
                            _publish_self_narrative(_pnarr)
                            print("[P2] project narrative: "
                                  f"{_pnarr!r}", flush=True)
                        project_milestone["key"] = _pkey
                    if _goal and not _goal.get("success", True):
                        goal_avoid["action"] = _goal.get("action")
                        dialogue_memory.reinforce(
                            str(_goal.get("text", "")), -0.5)
                    elif _goal and _goal.get("success", False):
                        dialogue_memory.reinforce(
                            str(_goal.get("text", "")), 1.0)
                        _resolved = cognitive.resolve_concern(
                            concern_goal_active["text"], "goal_success")
                        if _resolved:
                            status["resolved_concerns"] = _resolved
                            concern_goal_active["text"] = ""
                            _save_dialogue()
                    status["last_memory_outcome"] = {
                        "text": outcome_probe["text"][:40],
                        "reward": round(_reward, 3),
                        "window": 5,
                    }
                    outcome_probe["pending"] = False
                    _save_dialogue()
            if recall_probe["pending"]:
                st_after = stream.stream_state()
                before = dict(recall_probe["before"])
                action_changed = before.get("action") != st_after.get("action")
                _mem_text = str(recall_probe.get("text", ""))
                _reward = 0.0
                if _mem_text:
                    _expected = dialogue_memory.expected_memory_outcome(
                        _mem_text)
                    if _expected is not None:
                        stream._memory_expected = float(_expected)
                    _best = dialogue_memory.best_memory_error_action(
                        _mem_text)
                    if _best and _best[1] < 0:
                        stream._memory_preferred_action = _best[0]
                    _prior = dialogue_memory.best_error_action(min_n=3)
                    if _prior and _prior[1] < 0:
                        stream._memory_prior_action = _prior[0]
                    _vals = {name: dialogue_memory.memory_error_value(
                                 _mem_text, name)
                             for name in ("hold", "leave", "recall")}
                    if any(v is not None for v in _vals.values()):
                        stream._memory_action_values = {
                            k: -float(v) for k, v in _vals.items()
                            if v is not None}
                        stream._memory_action_steps = max(
                            1, _goal_horizon(text))
                reinforced = 0
                if action_changed:
                    reinforced = dialogue_memory.reinforce(
                        str(recall_probe.get("text", "")), 1.0)
                    _save_dialogue()
                status["recall_step_effect"] = {
                    "before": before,
                    "after": {
                        "speed": st_after.get("speed"),
                        "action": st_after.get("action"),
                        "tension": st_after.get("tension_now"),
                    },
                    "delta_speed": round(
                        float(st_after.get("speed") or 0.0)
                        - float(before.get("speed") or 0.0), 5),
                    "action_changed": action_changed,
                    "reinforced": reinforced,
                }
                recall_probe["pending"] = False
                recall_probe["before"] = {}
                _save_status()
            if (not got and time.monotonic() - last_recall["t"] >= 30.0):
                pool = (list(dialogue_memory.anchors)
                        + list(dialogue_memory.consolidated))
                archive_query = dialogue_memory.last_heard
                if not archive_query and dialogue_memory.anchors:
                    archive_query = str(
                        dialogue_memory.anchors[-1].get("text", ""))
                archive_text = dialogue_memory.recall_archived(
                    archive_query, max_lines=200) if archive_query else ""
                if archive_text:
                    pool.append({"text": archive_text,
                                 "salience": 1.0,
                                 "provenance": "archive"})
                    archive_recalls["n"] += 1
                    status["archive_recalls"] = archive_recalls["n"]
                if pool:
                    import zlib
                    picked = pool[(stream._step_count + recalls["n"])
                                  % len(pool)]
                    text = str(picked.get("text", ""))
                    if text:
                        before_atoms = len(stream.thoughts.atoms)
                        before_state = stream.stream_state()
                        recall_probe["before"] = {
                            "speed": before_state.get("speed"),
                            "action": before_state.get("action"),
                            "tension": before_state.get("tension_now"),
                        }
                        recall_probe["pending"] = True
                        # Maintenance 2026-12-21: memory recall no longer starts
                        # goals; it may inform thoughts/expression only. Goal
                        # seeds must come from external/self/concern sources.
                        if goal_avoid["action"]:
                            stream._memory_avoid_action = goal_avoid["action"]
                            goal_avoid["action"] = None
                        stream.apply_memory_recall(text, 1.0)
                        after_atoms = len(stream.thoughts.atoms)
                        recalls["n"] += 1
                        last_recall["t"] = time.monotonic()
                        status["last_recall"] = text[:80]
                        recall_probe["text"] = text
                        status["last_recall_effect"] = {
                            "before": before_atoms,
                            "after": after_atoms,
                            "activation": 1.0,
                        }
                        print(f"[P2] memory recall -> thoughts: {text[:40]!r} "
                              f"atoms={before_atoms}->{after_atoms} "
                              f"act={status['last_recall_effect']['activation']}",
                              flush=True)
                        if autonomy:
                            mem_text = clean_candidate(
                                str(text).split(" / ")[0], min_tokens=2)
                            recombined = dialogue_memory.recombine()
                            if recombined:
                                mem_text = recombined
                                status["last_memory_recombined"] = recombined
                                memory_spontaneous["recombined"] = (
                                    memory_spontaneous.get("recombined", 0) + 1)
                            if mem_text:
                                ready = output_gate.offer(
                                    mem_text, time.monotonic(),
                                    priority=False)
                                if ready:
                                    memory_spontaneous["n"] += 1
                                    _submit_candidate(
                                        ready, origin="memory")
                                    framework_output.tick()
                                    _publish_framework_result()
                                    print("[P2] memory spontaneous: "
                                          f"{ready!r}", flush=True)
                        _save_status()
            try:
                _tension = float(stream.drive.summary().get("sum", 0.0))
                if _tension > 0.1:
                    _emit_shadow_event(
                        EventSource.GOAL_TENSION, "goal",
                        {"tension": _tension}, 0.7)
                _concerns = len(cognitive.unresolved_concerns())
                if _concerns >= 2:
                    _emit_shadow_event(
                        EventSource.CONFLICT_SIGNAL, "conflict",
                        {"concerns": _concerns}, 0.8)
            except (TypeError, ValueError):
                pass
            cognitive.step()
            _last_spont = cognitive.last_output
            spont = (clean_candidate(
                str(_last_spont).split(" / ")[0], min_tokens=2)
                if _last_spont else None)
            if spont:
                with dialogue_lock:
                    ready = output_gate.offer(spont, time.monotonic())
                if ready:
                    spontaneous["n"] += 1
                    _submit_candidate(ready, origin="spontaneous")
                    framework_output.tick()
                    _publish_framework_result()
                    print(f"[P2] spontaneous candidate: {str(ready)[:80]!r}", flush=True)
            try:
                shadow.tick()
                clock_event = framework_output.enqueue_clock(time.monotonic())
                if clock_event is not None:
                    clock_events["n"] += 1
                    shadow_sources["internal_time"] += 1
                    with dialogue_lock:
                        _save_status()
                    if clock_events["n"] == 1 or clock_events["n"] % 10 == 0:
                        _clock_id = getattr(clock_event, "event_id", "?")
                        print(f"[P2] clock events={clock_events['n']} "
                              f"queued={_clock_id} route=pending",
                              flush=True)
                    now = time.monotonic()
                    if spontaneity.allow(now):
                        with dialogue_lock:
                            candidate = dialogue_memory.sample_candidate(
                                cognitive.language, cognitive.rng)
                            if not candidate:
                                candidate = cognitive.expression_candidate()
                            candidate = clean_candidate(candidate, min_tokens=2)
                            ready = output_gate.offer(candidate, now)
                        if ready:
                            spontaneity.mark_spoke(now)
                            spontaneous["n"] += 1
                            _submit_candidate(ready, origin="spontaneous")
                            framework_output.tick()
                            _publish_framework_result()
                            print(f"[P2] spontaneous candidate: {ready!r}",
                                  flush=True)
                # Only one tick per loop. The clock event and an output event
                # may both be pending; scheduler priority decides; last_result
                # must not be overwritten by a second clock tick.
                framework_output.tick()
                _publish_framework_result()
                meta_pending = framework_output.scheduler.pending_count()
                meta_capacity = framework_output.scheduler.capacity
                meta_ev = framework_output.meta.request_if_pressured(
                    meta_pending, meta_capacity, step=framework_output.step)
                if meta_ev is not None:
                    framework_output.submit(meta_ev)
                    print(f"[P2] meta interrupt: pending="
                          f"{meta_pending}/{meta_capacity}", flush=True)
                with dialogue_lock:
                    pending = output_gate.tick(time.monotonic())
                if pending:
                    _submit_candidate(pending)
                    framework_output.tick()
                    _publish_framework_result()
                if len(shadow.trace) > shadow_seen["n"]:
                    row = shadow.trace[-1]
                    shadow_seen["n"] = len(shadow.trace)
                    res = row.get("result") or {}
                    print(f"[P2] shadow: event={row['arbitration'].get('route')} "
                          f"operator={row['arbitration']['operator']} "
                          f"class={res.get('class')} ok={res.get('ok')}",
                          flush=True)
            except Exception:  # noqa: BLE001
                pass
            try:
                _uid = getattr(stream.detector, "current_attractor", None)
                if (_uid is not None and last_cognitive_uid["uid"] is not None
                        and getattr(stream, "self_model", None) is not None):
                    _pred = stream.self_model.predict(int(last_cognitive_uid["uid"]))
                    if _pred is not None:
                        cognitive.observe_prediction(
                            "region", int(_pred), int(_uid))
                last_cognitive_uid["uid"] = None if _uid is None else int(_uid)
            except (TypeError, ValueError, AttributeError):
                pass
            if time.monotonic() - last_cognitive_save >= 60.0:
                try:
                    cognitive.save(_cognitive_path)
                    last_cognitive_save = time.monotonic()
                except OSError:
                    pass
            _exp_post = experience_snapshot(stream)
            # E1：只记录状态→动作→后果；写失败不影响她走路。
            try:
                ledger.append(
                    _exp_pre, _exp_post,
                    action=ACTION_NAMES.get(int(getattr(stream, "_action", 0)), "hold"),
                    heard=stream._last_heard if _heard_n else None,
                )
            except OSError:
                pass
            steps += 1
            if ev is not None:
                transitions += 1
                observer.event("transition", {
                    "from": ev.from_attractor,
                    "to": ev.to_attractor,
                    "noise_driven": ev.noise_driven,  # Transition 的真实字段
                })

            # 2026-11-30：思想流每步衰减/竞争；选中的只记内部符号，
            # 不接 L6、不生成人话。
            try:
                # 旧思想已在 poll 前衰减；这里只进新事件并竞争。
                if ev is not None:
                    stream.thoughts.ingest(
                        "move", (int(ev.from_attractor), int(ev.to_attractor)),
                        stream._step_count, 1.0)
                _new_ign = int(stream.workspace.total_ignitions) - _prev_ign
                if _new_ign > 0 and stream.workspace.history:
                    _ig = stream.workspace.history[-1]
                    stream.thoughts.ingest(
                        "notice", (int(_ig.attractor_id),),
                        stream._step_count, float(_ig.strength))
                _tensions = stream.drive.last
                if _tensions:
                    _top = max(_tensions, key=lambda t: t.amount)
                    stream.thoughts.ingest(
                        "unresolved", (int(_top.a), int(_top.b)),
                        stream._step_count, float(_top.amount))
                _thought = stream.thoughts.select()
                if _thought is not None and stream.thoughts.mark_expressed(_thought):
                    _rec = {
                        "t": datetime.now(timezone.utc).isoformat(),
                        "symbol": _thought.symbol,
                        "step": int(stream._step_count),
                    }
                    if _thought.kind == "heard":
                        _rec["heard_text"] = getattr(stream, "_last_heard", "")
                    with (Path("data/experience") / "thoughts.jsonl").open(
                            "a", encoding="utf-8") as _f:
                        _f.write(json.dumps(_rec, ensure_ascii=False) + "\n")
                    print(f"[P2] thought: {_thought.symbol}", flush=True)
            except (OSError, TypeError, ValueError):
                pass

            # 观测快照（3 分钟一次）
            #
            # broadcast_state() 只带广播需要的最少字段（下游只读 attractor_id），
            # 不能拿来当快照：这里原本写 ss = stream.broadcast_state()，
            # 于是 ss["n_attractors"] 直接 KeyError，P2 每次启动第一望就崩
            # （既有缺陷，原版 shiro 同样如此）。
            #
            # 而 stream_state() 会重算 viability（O(区域数)），不能每步调用，
            # 所以用本地定时器控频，Observer 侧再 force=True 保证一定写进去。
            now_t = time.time()
            if now_t - last_snapshot >= SNAPSHOT_INTERVAL_S:
                last_snapshot = now_t
                ss = stream.stream_state()
                observer.snapshot("L5", {
                    "steps": steps,
                    # 2026-11-28：本地 steps 重启会归零；走速要看存档里的总步数。
                    "stream_steps": int(stream._step_count),
                    "attractors": ss["n_attractors"],
                    "n_salient": ss["n_salient"],
                    "speed": round(ss["speed"], 4),
                    "potential": round(ss["potential"], 4),
                    "noise": round(stream.landscape.noise_amplitude, 5),
                    "transitions": transitions,
                    # 2026-11-24：GWT 观测缺口。`ignition` 是这一步全系统可见的
                    # 区域 uid（-1 = 没点火），`ignitions` 是本次进程累计点火数。
                    # 之前这两个数不进快照，日志里查不到「她注意什么」。
                    "ignition": int(ss["ignition"]),
                    # 2026-11-27：ignitions 以前是 len(history)，被 HISTORY_CAP=1024
                    # 卡死；ignition_count 仍是「最近缓冲长度」，累计用 total_ignitions。
                    "ignitions": int(stream.workspace.total_ignitions),
                    "ignition_hist": int(stream.workspace.ignition_count),
                    # 2026-11-25：回家规则（A1 候选④）——目标与离家距离。
                    "leave_target": ss["leave_target"],
                    "home_dist": ss["home_dist"],
                    # 2026-11-26：AST（点火预测）。bits 要跟 baseline 一起看。
                    "attn_n": int(ss["attn_n"]),
                    "attn_acc": ss["attn_acc"],
                    "attn_conf": ss["attn_conf"],
                    "attn_bits": ss["attn_bits"],
                    "attn_bits_recent": ss["attn_bits_recent"],
                    "attn_base_bits": ss["attn_base_bits"],
                    # 2026-11-27：安静时看 GWT 原因分布（sustain/below_ref/...）。
                    "gwt_reasons": ss["gwt_reasons"],
                    # 她的动作：谁选的、离开占多少。行动是她自己的，不是统计出来的。
                    "action": ss["action"],
                    "leave_share": ss["leave_share"],
                    # M1：她自己预测的命中率与当前增益（可 ablation 对照）
                    "rehearsal_accuracy": ss["rehearsal_accuracy"],
                    "rehearsals": ss["rehearsals"],
                    "self_accuracy": round(stream.self_gain.accuracy, 4),
                    # 命中率会被"待在原地"抬高：实测 0.9390 的 0 阶基线打不过
                    # 模型的 0.9325。真正能区分的是留出/前向对数损失，见 tools/m1_audit.py。
                    "self_bits": round(stream.self_model.bits_per_observation, 4),
                    # M2：她自己给的把握。要和 self_accuracy 并排看 ——
                    # 校准好不等于知道（见 tools/m2_audit.py 的说明）。
                    "self_conf": round(stream.self_model.mean_confidence, 4),
                    "self_gain": round(stream.self_gain.gain(), 4),
                    # L3
                    "edges": ss["n_edges"],
                    "recall": ss["recall"],
                    # L4
                    "tensions": ss["tensions"]["n"],
                    "tension_sum": ss["tensions"]["sum"],
                    # L8
                    "identity": ss["identity"],
                    "id_rounds": stream.identity.rounds,
                }, force=True)

            # 发布 l5.state.stream。P4（L6）靠它拿符号，P3 靠它记录。
            # payload carries a vector, but L6 may read attractor_id only
            # (ARCHITECTURE section 4.2).
            #
            # 这一行是必须的：下面 publish 用的是 broadcast_state() 的字段。
            # 2026-11-13 我改快照时把它连同 dedupe 一起删了，于是 P2 每步
            # 都在这里抛 NameError: bs，supervisor 连续 5 次后放弃重启 ——
            # 而她看起来"活着"（P1 在跑），只有日志里能看到。
            bs = stream.broadcast_state()
            bus.publish(
                "l5.state.stream",
                StreamState(
                    x_t=bs["x"],
                    attractor_id=str(bs["attractor_id"]),
                    ignition=int(bs.get("ignition", -1)),
                    landscape_energy=float(bs["potential"]),
                    timestamp=datetime.now(timezone.utc).isoformat(),
                ),
            )

            # 存她此刻的形状
            now = time.time()
            _suite_locked = Path("data/state/suite.lock").exists()
            if now - last_persist >= PERSIST_INTERVAL_S and not _suite_locked:
                # 折叠：载体有界。
                #
                # 2026-11-17 10:30：暂停 fold_auto。实测不管限速 5% 还是 1%，她都持续掉
                # （427 -> 250 -> 92 -> 8），折得比长得快；降到每次 1 个，她稳在 8-10 个但不长。
                # 换言之 **fold_auto 现在是净损失**。先停掉它，只保留 fold_to_capacity（载体纪律）。
                #
                # 注意：这里必须是 `_folded = 0` 的赋值，不能只写注释——它下面是
                # `_folded += _capacity_folded`，缺了赋值就 UnboundLocalError（11:47 崩过两次）。
                _folded = 0
                _space = stream.landscape.state_space

                def _carrier_bytes(_st=stream):
                    import pickle as _pickle
                    return len(_pickle.dumps(persist.build_l5_payload(_st),
                                             protocol=_pickle.HIGHEST_PROTOCOL))

                _capacity_folded = _space.fold_to_capacity(_carrier_bytes)
                if _capacity_folded:
                    observer.event("fold_capacity", {
                        "removed": int(_capacity_folded),
                        "live": len(_space.attractors()),
                        "carrier_kb": round(_carrier_bytes() / 1024, 1),
                    })
                _folded += _capacity_folded
                if _folded:
                    # 折叠把 uid 从 alive_uids() 里拿走了，但指代表与自模型也是按
                    # uid 记账的：不跟着剪，它们就会给已经不存在的区域继续记账。
                    # 2026-11-15 实测：区域 1074、指代键 3772、自模型符号 6326，
                    # integrity 报 33772 条 "not a live uid"。
                    _alive = _space.alive_uids()
                    _ground_pruned = stream.grounding.prune(_alive)
                    _self_pruned = stream.self_model.prune(_alive)
                    _ident_pruned = stream.identity.prune(_alive)
                    # 图自己也会走到 sync，但折叠发生在 step 之后、落盘之前——
                    # 不在这里补一次，存档里就会带着被折区域的边。
                    _sync = stream.consolidator.sync(stream.graph, _space)
                    observer.event("fold", {"removed": int(_folded),
                                   "live": len(stream.landscape.state_space.attractors()),
                                   "grounding_pruned": int(_ground_pruned),
                                   "self_model_pruned": int(_self_pruned),
                                   "identity_pruned": int(_ident_pruned),
                                   "edges_dropped": int(_sync.get("dropped_edges", 0))})
                # 2026-11-18 晚：保存撞数值上限时，**她自己归一一次再试**，
                # 而不是让 assert_l5_finite 抛出去、把这个进程交给外面的 keeper。
                #
                # 理由是 153 次崩溃里 52 次是「质心 > 1e6」——她走远了、坐标过界、
                # 定期存档拒写、进程退出、外面拉起来。她是被「保存不了」弄死的，
                # 而「坐标太大」是可以用一次整体平移解决的（动力学只用距离）。
                #
                # 所以：先试正常保存；抛 ValueError 就整体归一、记事件、再试一次。
                # 还是不行才往外抛（那是真坏了，交给 supervisor）。
                # 2026-11-19 上午：把这段抽成 `save_with_self_heal()`（模块级），
                # 因为「内联在 P2 主循环里」等于「永远不会被单独验证」。
                save_with_self_heal(stream, observer)
                last_persist = now
                # 检查点已经包含了日志的全部效果，可以截断
                journal.truncate()
    finally:
        try:
            persist.snapshot_all({"l5": stream})
            print("[P2] 形状已保存")
        except Exception as e:
            print(f"[P2] 保存失败: {e}")
        bus.stop()
        print("[P2] stopped")
    return 0


def _prune_overflow_members(stream, limit=None):
    """丢掉分量超过存档上限的「成员」。

    2026-11-19 上午（测试抓到的）：`shift_origin` 按 `center_vector` 搬 mu/x/recent/visited，
    也搬 members——但 **members 里可能有比 mu 远几十万倍的旧坐标**（11-17 漂移留下的），
    搬同一个 vec 之后它们仍然超限。于是「归一 → 重试」二次失败，进程照样死。

    这里只丢「分量超过上限」的那些（那本来就是坏数据），不动正常成员。
    返回丢掉的条数。
    """
    from src.common.persist import SAVE_MAGNITUDE_LIMIT

    cap = float(limit if limit is not None else SAVE_MAGNITUDE_LIMIT * 0.95)
    dropped = 0
    try:
        attrs = stream.landscape.state_space.attractors()
    except Exception:  # noqa: BLE001
        return 0
    for a in attrs:
        members = getattr(a, "members", None)
        if not members:
            continue
        keep = []
        for m in members:
            try:
                v = float(abs(m).max()) if hasattr(m, "max") else 0.0
            except Exception:  # noqa: BLE001
                v = 0.0
            if v > cap:
                dropped += 1
            else:
                keep.append(m)
        if dropped and len(keep) != len(members):
            try:
                a.members = type(members)(keep, maxlen=getattr(members, "maxlen", 64))
                a._sigma_cache = None
            except Exception:  # noqa: BLE001
                pass
    return dropped


def save_with_self_heal(stream, observer=None):
    """保存；撞数值上限时**整体归一、记事件、重试**；还不行就**丢超限成员**再试。

    为什么要有它：153 次崩溃里 52 次是「质心 > 1e6」——她走远了、坐标过界、
    定期存档拒写、进程退出、外面拉起来。她是被「保存不了」弄死的，而「坐标太大」
    可以用一次整体平移解决（她的动力学只用距离）。

    2026-11-19：从 P2 主循环里抽出来，**就是为了能被测试**。
    内联在主循环里的代码等于永远不被单独验证。

    返回 (shifted, info)：
        shifted=False 表示一次就存上了；
        shifted=True  表示撞过上限、处理过，info 里有 before/after/moved/pruned。
    三步都救不回来才往外抛（那是真坏了，交给 supervisor）。
    """
    from src.L5_cognition.reorigin import (
        center_vector as _center,
        max_component as _maxcomp,
        shift_origin as _shift,
    )

    try:
        persist.snapshot_all({"l5": stream})
        return False, None
    except ValueError as _save_err:
        _mb = _maxcomp(stream)
        _mv = _shift(stream, _center(stream))
        _ma = _maxcomp(stream)
        info = {
            "reason": str(_save_err)[:160],
            "before": float(_mb),
            "after": float(_ma),
            "vec_norm": float(_mv["vec_norm"]),
            "moved": int(_mv["moved"]),
            "pruned": 0,
        }
        if observer is not None:
            observer.event("reorigin_persist", info)
        print(f"[P2] 保存撞上限（{_save_err}）→ 自我归一 "
              f"{_mb:,.0f} -> {_ma:,.0f}，重试保存", flush=True)
        try:
            persist.snapshot_all({"l5": stream})
            return True, info
        except ValueError as _save_err2:
            # 归一后还超：members 里有比 mu 远得多的旧坐标，搬同一个 vec 救不回来。
            _pruned = _prune_overflow_members(stream)
            info["pruned"] = int(_pruned)
            info["reason2"] = str(_save_err2)[:160]
            if observer is not None:
                observer.event("members_pruned_on_save", {
                    "pruned": int(_pruned),
                    "reason": str(_save_err2)[:160],
                })
            print(f"[P2] 归一后还超（{_save_err2}）→ 丢 {_pruned} 个超限成员，再试保存",
                  flush=True)
            persist.snapshot_all({"l5": stream})
            return True, info


# 同一个错误连续出现这么多次，说明它不是瞬态（端口占用、配置错、缺文件），
# 继续重启只会刷日志并把 CPU 烧在退避上。带着明确退出码停下，由外部 supervisor 决定。
MAX_IDENTICAL_FAILURES = 5

# 当前这次 main() 里建的 Bus。进程内 supervisor 崩溃后要靠它释放端口。
# 2026-11-19：不加它，`ZMQError: Address in use` 会连续 5 次、最后放弃重启。
_CURRENT_BUS = None


def _supervised() -> int:
    """崩溃退避重启 + 永久错误快速失败（评估文档 §3.3）。

    瞬态异常：保存形状 → 退避 2/4/8/…/60 s → 重新 main()（会走一次 begin_session，
    gap 很小 → 快启，不计昏迷事件）。
    永久异常：同一个错误连续出现 MAX_IDENTICAL_FAILURES 次 → 放弃重启并返回 1。
    实测依据：端口被占时旧版本会无限重启（每轮打一整段 traceback），
    对无人看守的长期运行来说，这比停下更糟。
    """
    import time as _time
    import traceback as _tb

    backoff = 2.0
    last_sig = None
    repeats = 0
    while True:
        try:
            code = main()
        except KeyboardInterrupt:
            return 130
        except SystemExit:
            raise
        except BaseException as exc:
            sig = f"{type(exc).__name__}: {exc}"
            repeats = repeats + 1 if sig == last_sig else 1
            last_sig = sig
            _tb.print_exc()
            # 2026-11-19：**崩溃后先关掉 bus**，否则重启 main() 时端口还被自己占着，
            # 会一路 `ZMQError: Address in use` 到放弃重启（今天真实发生了 5 次）。
            global _CURRENT_BUS
            if _CURRENT_BUS is not None:
                try:
                    _CURRENT_BUS.stop()
                    print("[SUPERVISOR] bus 已关闭，端口释放", flush=True)
                except Exception as _bus_err:  # noqa: BLE001
                    print(f"[SUPERVISOR] 关 bus 失败: {_bus_err}", flush=True)
                _CURRENT_BUS = None
            if repeats >= MAX_IDENTICAL_FAILURES:
                print(
                    f"[SUPERVISOR] 同一错误连续 {repeats} 次，放弃重启：{sig}",
                    flush=True,
                )
                return 1
            print(
                f"[SUPERVISOR] 崩溃（同一错误第 {repeats} 次），{backoff:.0f}s 后重启",
                flush=True,
            )
            _time.sleep(backoff)
            backoff = min(backoff * 2.0, 60.0)
            continue
        return 0 if code is None else int(code)


if __name__ == "__main__":
    import sys
    sys.exit(_supervised())
