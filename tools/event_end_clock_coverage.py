"""Stage G: frozen-100 event start + duration -> end clock coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import event_end_clock_cn  # noqa: E402

DIG = "零一二三四五六七八九"
START = [("上午八点", 8 * 60), ("上午十点半", 10 * 60 + 30), ("下午两点", 14 * 60),
         ("下午三点半", 15 * 60 + 30), ("晚上七点", 19 * 60), ("晚上十一点", 23 * 60)]
DURATIONS = [("半小时", 30)]
for _h in range(1, 10):
    c = DIG[_h] if _h < 10 else "十"
    DURATIONS.append((c + "小时", _h * 60))
for _m in range(15, 91, 15):
    if _m < 10:
        c = DIG[_m]
    elif _m < 20:
        c = "十" + (DIG[_m - 10] if _m > 10 else "")
    else:
        c = DIG[_m // 10] + "十" + (DIG[_m % 10] if _m % 10 else "")
    DURATIONS.append((c + "分钟", _m))


def main():
    ok = 0
    for i in range(100):
        s, hm = START[i % len(START)]
        dur_text, mins = DURATIONS[i % len(DURATIONS)]
        end = (hm + mins) % 1440
        text = f"{s}开始，持续{dur_text}"
        ok += int(event_end_clock_cn(text) == f"{end // 60:02d}:{end % 60:02d}")
    print(f"zh event-end-clock frozen100: {ok}/100")


if __name__ == "__main__":
    main()

