"""
src/runtime/process_4_voice.py

P4: the language interface. Two directions, both through one codec.

Output
------
L5 symbols are read from `l5.state.stream`; when a transition happens, the
symbols are handed to the LLM adapter, which writes a sentence to
data/output/utterances-YYYYMMDD.jsonl. The adapter returns None by design, so
nothing it produces can flow back into cognition.

Input
-----
Lines typed into this process (or appended to data/input/inbox.txt by any other
means) are encoded into a numeric signal and published on `l6.text.signal`.
P1 consumes that topic and feeds it into the predictor chain.

The two directions are deliberately separate. Speaking does not alter the state
that generates speech; hearing does not depend on whether speech occurred.

Encoding
--------
Text -> vector is done by src/L6_expression/encoder.py. With DEEPSEEK_API_KEY
present it uses the model constrained to emit JSON only; otherwise it falls back
to a deterministic hash encoder. Which one was used is recorded with every
signal, so a log cannot be misread as having used the model when it did not.

Why a file as well as stdin
---------------------------
Typing into a process that runs in the background is not always practical, and
the desktop client cannot write to stdin. Appending a line to inbox.txt is
equivalent and works from anywhere. The file is truncated after being read, so
each line is delivered once.
"""

from __future__ import annotations

import json
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.abspath(_os.path.join(_os.path.dirname(__file__), "..", "..")))

import signal
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from src.common.bus import Bus
from src.common.types import TextSignalEvent, safe_from_json
from src.L6_expression.llm_adapter import TemplateAdapter
from src.L6_expression.encoder import make_encoder

for _stream in (_sys.stdout, _sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def _set_console_title() -> None:
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleTitleW("爱莉｜声音（P4）")
    except (AttributeError, OSError):
        pass

INBOX = Path("data/input/inbox.txt")
HEARTBEAT = Path("data/logs/P4.heartbeat")
BOOT = Path("data/logs/P4.boot.json")
GATE_STATE = Path("data/state/l6_gate.json")
INTENTS = Path("data/state/l6_intents.jsonl")
INTERACTIVE = Path("data/state/l6_interactive")  # deprecated; 撤回 prompt 交互
MAX_INTENTS = 512
POLL_S = 0.5


def append_intent(symbols: dict, path: Path = INTENTS, max_lines: int = MAX_INTENTS) -> None:
    """闸开但翻译器缺席时，留下“她想说什么”的符号记录；不生成文字。"""
    rec = {
        "t": datetime.now(timezone.utc).isoformat(),
        "symbols": symbols,
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        lines = path.read_text(encoding="utf-8").splitlines()
        if len(lines) > max_lines:
            path.write_text("\n".join(lines[-max_lines // 2:]) + "\n", encoding="utf-8")
    except OSError:
        pass


_P4_LOCK = None


def _acquire_instance_lock():
    global _P4_LOCK
    path = Path("data/state/p4.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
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
    except OSError:
        try:
            fh.close()
        except Exception:  # noqa: BLE001
            pass
        return None
    fh.seek(0)
    fh.truncate()
    fh.write(str(_os.getpid()))
    fh.flush()
    _P4_LOCK = fh
    return fh


def main() -> int:
    try:
        _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    if _acquire_instance_lock() is None:
        print("[P4] another instance holds p4.lock; exiting", flush=True)
        return 0
    _set_console_title()
    log_dir = Path("data/logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    INBOX.parent.mkdir(parents=True, exist_ok=True)

    import src.common.persist as persist
    from src.L5_cognition.stream import Stream

    stream = Stream(dim=128)
    if not persist.load_l5(stream):
        print("[P4] no L5 structure yet; start P2 first to build some")
    else:
        ss = stream.stream_state()
        print(f"[P4] read L5 structure: attractors={ss['n_attractors']} "
              f"salient={ss['n_salient']}")

    # 2026-11-29 撤回：不能用 prompt/LLM 把位置遥测装成她的话。
    # L6 保持静默，直到她自己的状态里有可表达的语言表示（不是编号）。
    print("[P4] effector: renders l6.expression (no local cognition)")
    adapter = TemplateAdapter(out_dir="data/output")
    # P4 has no CognitiveCycle: decisions live in P2.

    encoder, enc_kind = make_encoder(dim=128)

    from src.L3_memory.heard import HeardMemory
    heard_mem = HeardMemory()
    print(f"[P4] input encoder: {enc_kind}")

    bus = Bus("P4")
    from src.L6_expression.gate import SpeechGate
    gate = SpeechGate()
    # 2026-11-29：L6 状态连续性。闸记得“说过哪对区域”，重启不该从零开始。
    restored = False
    try:
        if GATE_STATE.exists():
            gate.restore(json.loads(GATE_STATE.read_text(encoding="utf-8")))
            restored = True
            print(f"[P4] gate restored: said={gate.said_count}")
    except (OSError, ValueError, TypeError):
        pass
    try:
        BOOT.write_text(json.dumps({
            "t": datetime.now(timezone.utc).isoformat(),
            "pid": _os.getpid(),
            "gate_restored": restored,
            "said": gate.said_count,
        }, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    stop = threading.Event()
    last_published = {"k": None}
    last_view = {"aid": -1}
    seen = {"n": 0}
    last_said = {"text": None}
    last_spoken_turn = {"n": None}
    last_turn = {"n": -1}
    last_session = {"id": None}

    def append_utterance(text: str, note: str = "learned-express",
                         latency_ms: float | None = None,
                         turn_id: int | None = None) -> None:
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        path = Path("data/output") / f"utterances-{day}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        row = {"t": datetime.now(timezone.utc).isoformat(),
               "text": text, "ok": True, "note": note}
        if latency_ms is not None:
            row["receive_latency_ms"] = latency_ms
        if turn_id is not None:
            row["turn_id"] = int(turn_id)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def save_gate() -> None:
        try:
            GATE_STATE.parent.mkdir(parents=True, exist_ok=True)
            GATE_STATE.write_text(
                json.dumps(gate.state(), ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    # ---------- output path ----------

    def on_stream(topic, obj):
        aid = getattr(obj, "attractor_id", -1)
        ign = getattr(obj, "ignition", -1)
        last_view["aid"] = int(aid)
        last_published["k"] = aid

    def on_expression(topic, obj):
        text = getattr(obj, "text", "")
        if text:
            tags = getattr(obj, "tags", {}) or {}
            origin = str(tags.get("origin", "") or "unknown")
            turn_id = tags.get("turn")
            session = str(tags.get("session", "") or "")
            if session and session != last_session["id"]:
                if last_session["id"] is not None:
                    print(f"[P4] session changed {last_session['id']} -> "
                          f"{session}; turn reset", flush=True)
                last_session["id"] = session
                last_turn["n"] = -1
            try:
                turn_n = int(turn_id) if turn_id is not None else None
            except (TypeError, ValueError):
                turn_n = None
            if turn_n is not None and turn_n < last_turn["n"]:
                print(f"[P4] stale turn dropped: t{turn_n} < "
                      f"t{last_turn['n']} text={text!r}", flush=True)
                return
            if turn_n is not None:
                last_turn["n"] = max(last_turn["n"], turn_n)
            same_turn = (turn_n is None
                         or turn_n == last_spoken_turn["n"])
            if text == last_said["text"] and same_turn:
                print(f"[P4] duplicate in same turn dropped: {text!r}",
                      flush=True)
                return
            latency_ms = None
            try:
                raw_t = str(getattr(obj, "t_event", "") or "")
                if raw_t:
                    sent = datetime.fromisoformat(raw_t.replace("Z", "+00:00"))
                    latency_ms = round(
                        (datetime.now(timezone.utc) - sent).total_seconds()
                        * 1000, 2)
            except (TypeError, ValueError):
                pass
            suffix = "" if latency_ms is None else f" +{latency_ms}ms"
            turn_text = "" if turn_id is None else f" t{turn_id}"
            print(f"[P4] say ({origin}{turn_text}{suffix}): {text}")
            last_said["text"] = text
            last_spoken_turn["n"] = turn_n
            encoder = str(getattr(obj, "encoder", "") or "")
            note = (f"framework-exit:{origin}" if encoder == "framework-exit"
                    else encoder or "learned-express")
            append_utterance(text, note=note, latency_ms=latency_ms,
                             turn_id=turn_id)

    bus.subscribe(
        "l5.state.stream", on_stream,
        parser=lambda s: safe_from_json(_StreamView, s),
        owner_module="src.L6_expression.gate",
    )
    bus.subscribe(
        "l5.expression", on_expression,
        parser=lambda s: safe_from_json(TextSignalEvent, s),
        owner_module="src.L6_expression.gate",
    )

    # ---------- input path ----------

    def deliver(text: str) -> None:
        text = (text or "").strip()
        if not text:
            return
        sig = encoder.encode(text)
        if sig is None:
            print(f"[P4] encoder rejected input ({(encoder.last_error or 'unknown')})")
            return
        bus.publish("l6.text.signal", TextSignalEvent(
            vector=[float(x) for x in sig.vector],
            tags=dict(sig.tags),
            text=sig.text,
            encoder=enc_kind,
            t_event=datetime.now(timezone.utc).isoformat(),
        ))
        seen["n"] += 1
        print(f"[P4] in ({enc_kind}) [{seen['n']}]: {sig.text[:40]}")
        # 2026-11-30：外部记录给观察者；内部经历稍后由 P2 接进 ΔT。
        try:
            _aid = getattr(getattr(stream, "detector", None),
                           "current_attractor", None)
            heard_mem.append(
                sig.text,
                source=enc_kind,
                context={
                    "uid": None if _aid is None else int(_aid),
                    "energy": round(float(getattr(stream, "energy", 0.0)), 4),
                    "attention_bits": round(float(getattr(
                        getattr(stream, "attention", None), "recent_bits", 0.0)), 4),
                    "t_event": datetime.now(timezone.utc).isoformat(),
                },
            )
        except OSError:
            pass
        # 2026-11-29 撤回：不再在输入后生成“位置报告”。只说她自己状态里的话。

    def drain_inbox() -> None:
        """Read whole lines from the inbox and clear them."""
        if not INBOX.exists():
            return
        try:
            raw = INBOX.read_text(encoding="utf-8")
        except OSError:
            return
        if not raw.strip():
            return
        try:
            INBOX.write_text("", encoding="utf-8")
        except OSError:
            return
        for line in raw.splitlines():
            deliver(line)

    def stdin_loop() -> None:
        try:
            for line in _sys.stdin:
                if stop.is_set():
                    break
                deliver(line)
        except Exception:
            pass

    def on_sig(signum, frame):
        stop.set()

    signal.signal(signal.SIGINT, on_sig)
    signal.signal(signal.SIGTERM, on_sig)

    print("[P4] what is said here represents the current state, not a decision")
    print("[P4] output: data/output/utterances-*.jsonl")
    print(f"[P4] input : type here, or append lines to {INBOX}")

    t_stdin = threading.Thread(target=stdin_loop, daemon=True)
    t_stdin.start()

    try:
        while not stop.is_set():
            drain_inbox()
            # 2026-11-29：L6 连续性观测。P4 以前没有心跳，断电/崩溃只能靠日志猜。
            try:
                HEARTBEAT.write_text(
                    datetime.now(timezone.utc).isoformat(), encoding="utf-8")
            except OSError:
                pass
            stop.wait(POLL_S)
    finally:
        bus.stop()
        print("[P4] stopped")
    return 0


# Lightweight view: reads attractor_id from the L5 broadcast, never the vector
from dataclasses import dataclass


@dataclass
class _StreamView:
    """
    Reads attractor_id from the L5 broadcast only.

    x is parsed but used as a placeholder. The guard is on the LLM side: the
    whitelist in translate() drops x.
    """
    attractor_id: int = -1
    x: list = None

    @classmethod
    def from_json(cls, s: str) -> "_StreamView":
        d = json.loads(s)
        raw = d.get("attractor_id", "-1")
        try:
            aid = int(raw)
        except (TypeError, ValueError):
            aid = -1
        return cls(attractor_id=aid, x=d.get("x_t", []))


# 同一个错误连续出现这么多次，说明它不是瞬态（端口占用、配置错、缺文件），
# 继续重启只会刷日志并把 CPU 烧在退避上。带着明确退出码停下，由外部 supervisor 决定。
MAX_IDENTICAL_FAILURES = 5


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

