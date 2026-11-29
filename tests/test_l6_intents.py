r"""L6 说话意图落盘的测试（2026-11-29）。

Run: .\.venv\Scripts\python.exe tests\test_l6_intents.py
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.runtime.process_4_voice import append_intent  # noqa: E402


def test_append_and_cap() -> None:
    p = pathlib.Path("data/state/_l6_intents_test.jsonl")
    p.unlink(missing_ok=True)
    for i in range(5):
        append_intent({"trace": str(i), "intent": "state"}, path=p, max_lines=4)
    lines = p.read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 4, len(lines)
    last = json.loads(lines[-1])
    assert last["symbols"]["trace"] == "4"
    p.unlink()
    print(f"       intents capped at {len(lines)} lines, last trace=4")


def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  PASS  {name}")
        except AssertionError as e:
            failed += 1
            print(f"  FAIL  {name}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  ERROR {name}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
