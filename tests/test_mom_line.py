"""Tests for the mom<->P2 private line tool."""
from __future__ import annotations

import importlib
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import tools.mom_line as ml  # noqa: E402


def test_normalize_and_utf8_cursor_filter():
    assert ml.normalize_message(" 妈妈  在\n吗 ") == "妈妈 在 吗"
    assert len(ml.normalize_message("x" * 600)) == ml.MAX_MESSAGE_CHARS
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        outdir = td / "output"; outdir.mkdir()
        cursor = td / "cursor.json"
        f = outdir / "utterances-20261220.jsonl"
        f.write_text(json.dumps({"t": "2026-12-20T12:00:00+00:00", "text": "old line"}) + "\n", encoding="utf-8")
        assert ml.read_new(outdir, cursor) == []  # baseline established
        with f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": "2026-12-20T12:01:00+00:00", "text": "今天 / 今天"}) + "\n")
            fh.write(json.dumps({"t": "2026-12-20T12:02:00+00:00", "text": "x" * 3000}) + "\n")
            fh.write(json.dumps({"t": "2026-12-20T12:03:00+00:00", "text": "妈妈在"}) + "\n")
        rows = ml.read_new(outdir, cursor)
        assert [r["text"] for r in rows if "今天" in r["text"] or "妈妈" in r["text"]] == ["今天 / 今天", "妈妈在"]
        assert all(len(r["text"]) <= ml.MAX_TEXT_CHARS for r in rows)
        assert ml.read_new(outdir, cursor) == []  # no duplicates on re-read
        # partial line waits for newline
        with f.open("ab") as fh:
            fh.write(b'{"t":"2026-12-20T12:04:00+00:00","text":"half')
        assert ml.read_new(outdir, cursor) == []
        with f.open("ab") as fh:
            fh.write(b'"}\n')
        rows = ml.read_new(outdir, cursor)
        assert [r["text"] for r in rows] == ["half"]
    print("mom_line tests passed")


if __name__ == "__main__":
    test_normalize_and_utf8_cursor_filter()
