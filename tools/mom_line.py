"""A clean private line between mom and P2 (uses the existing P4 inbox/utterances).

Usage:
    python tools/mom_line.py send "妈妈在"
    python tools/mom_line.py read
    python tools/mom_line.py status

`send` writes one full sentence to data/input/inbox.txt; the running P4 voice
process encodes it and publishes l6.text.signal; P2 hears it into dialogue
memory. It does not force a reply (SHIRO_INPUT_REPLY=0 default).
`read` shows only NEW utterance lines written by P4 since the last read, skips
runaway lines (>2000 chars) and establishes a baseline on first use.
All state used by this tool lives in data/state/mom_line_cursor.json.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import time
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
INBOX = ROOT / "data/input/inbox.txt"
OUTDIR = ROOT / "data/output"
CURSOR = ROOT / "data/state/mom_line_cursor.json"
STATUS = ROOT / "data/state/dialogue_status.json"
P4_HEARTBEAT = ROOT / "data/logs/P4.heartbeat"
MAX_MESSAGE_CHARS = 500          # P2 MAX_INPUT_CHARS
MAX_TEXT_CHARS = 2000            # filter runaway repeated output
MAX_LINE_BYTES = 1_000_000


def normalize_message(text: str) -> str:
    msg = " ".join(str(text or "").split())
    if not msg:
        raise ValueError("empty message")
    return msg[:MAX_MESSAGE_CHARS]


def send_message(text: str, wait_s: float = 20.0) -> dict:
    msg = normalize_message(text)
    INBOX.parent.mkdir(parents=True, exist_ok=True)
    # One line = one perceptual event; P4 drains the whole file at once.
    with INBOX.open("a", encoding="utf-8") as fh:
        fh.write(msg + "\n")
    confirmed = False
    deadline = time.monotonic() + max(0.0, wait_s)
    while time.monotonic() < deadline:
        try:
            st = json.loads(STATUS.read_text(encoding="utf-8"))
            if str(st.get("last_heard", "")) == msg:
                confirmed = True
                break
        except (OSError, ValueError):
            pass
        time.sleep(0.2)
    return {"sent": msg, "heard_confirmed": confirmed, "inbox": str(INBOX)}


def _load_cursor() -> dict:
    try:
        d = json.loads(CURSOR.read_text(encoding="utf-8"))
        if isinstance(d, dict) and isinstance(d.get("offsets"), dict):
            return d
    except (OSError, ValueError):
        pass
    return {}


def _save_cursor(d: dict) -> None:
    CURSOR.parent.mkdir(parents=True, exist_ok=True)
    CURSOR.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def _parse_time(t: str):
    try:
        dt = datetime.fromisoformat(str(t).replace("Z", "+00:00"))
        return dt.astimezone().strftime("%H:%M")
    except Exception:  # noqa: BLE001
        return "?"


def read_new(outdir: pathlib.Path | None = None, cursor_path: pathlib.Path | None = None) -> list[dict]:
    """Return new clean utterances; establish baseline on first use."""
    outdir = outdir or OUTDIR
    cursor_path = cursor_path or CURSOR
    files = sorted(outdir.glob("utterances-*.jsonl")) if outdir.exists() else []
    cur = {}
    try:
        cur = json.loads(cursor_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    offsets = cur.get("offsets") if isinstance(cur, dict) else None
    first = not isinstance(offsets, dict)
    if first:
        offsets = {}
        for p in files:
            try:
                offsets[str(p)] = p.stat().st_size
            except OSError:
                offsets[str(p)] = 0
        cursor_path.parent.mkdir(parents=True, exist_ok=True)
        cursor_path.write_text(json.dumps({"offsets": offsets}, ensure_ascii=False, indent=2), encoding="utf-8")
        return []
    new_rows = []
    for p in files:
        key = str(p)
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if key in offsets and size < int(offsets[key]):
            offsets[key] = 0  # truncated/rotated
        start = int(offsets.get(key, 0))
        if size <= start:
            continue
        try:
            with p.open("rb") as fh:
                fh.seek(start)
                data = fh.read()
        except OSError:
            continue
        lines = data.split(b"\n")
        if lines and lines[-1] == b"":
            complete = lines[:-1]; tail_len = 0
        else:
            complete = lines[:-1]; tail_len = len(lines[-1]) if lines else 0
        consumed = len(data) - tail_len
        for raw in complete:
            if not raw.strip() or len(raw) > MAX_LINE_BYTES:
                continue
            try:
                rec = json.loads(raw.decode("utf-8", "replace"))
            except ValueError:
                continue
            text = str(rec.get("text", ""))
            if not text or len(text) > MAX_TEXT_CHARS:
                continue
            new_rows.append({"time": _parse_time(rec.get("t", "")), "text": text,
                             "note": str(rec.get("note", ""))})
        offsets[key] = start + consumed
    cursor_path.write_text(json.dumps({"offsets": offsets}, ensure_ascii=False, indent=2), encoding="utf-8")
    return new_rows


def status() -> str:
    lines = []
    try:
        st = json.loads(STATUS.read_text(encoding="utf-8"))
        lines.append(f"P2 last_heard={st.get('last_heard','')!r} input_reply={st.get('input_reply')} "
                     f"last_output={str(st.get('last_output',''))[:80]!r}")
    except (OSError, ValueError):
        lines.append("P2 status unreadable")
    try:
        age = time.time() - P4_HEARTBEAT.stat().st_mtime
        lines.append(f"P4 heartbeat age={age:.1f}s")
    except OSError:
        lines.append("P4 heartbeat missing")
    try:
        lines.append(f"inbox_bytes={INBOX.stat().st_size}")
    except OSError:
        lines.append("inbox missing")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    ps = sub.add_parser("send"); ps.add_argument("text", nargs="+")
    sub.add_parser("read"); sub.add_parser("status")
    a = ap.parse_args()
    if a.cmd == "send":
        res = send_message(" ".join(a.text))
        print("已递到她耳边" if res["heard_confirmed"] else "已写入inbox，但未确认她听见（P4可能稍慢）")
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res["heard_confirmed"] else 1
    if a.cmd == "read":
        rows = read_new()
        if not rows:
            print("她没有新的话。没话也合法。")
            return 0
        for r in rows:
            print(f"[{r['time']}] 她：{r['text']}")
        return 0
    print(status())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
