"""低优先级全量测试（2026-11-28）。

用法（她活着的时候必须这样跑）：
    .\\.venv\\Scripts\\python.exe tools/run_suite.py

两道保护：
1. 进程优先级降到 BELOW_NORMAL（子进程继承），不跟 P1/P2/P3 抢 CPU；
2. 运行期间放 `data/state/keeper.hold`，keeper 不会因为心跳变慢而重启她
   （keeper 需是 2026-11-28 之后的新版）。
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOLD = ROOT / "data" / "state" / "keeper.hold"
SUITE_LOCK = ROOT / "data" / "state" / "suite.lock"
WAL_SNAPSHOT = ROOT / "data" / "exp" / "suite_l5.wal"
TESTS = ROOT / "tests"
PY = ROOT / ".venv" / "Scripts" / "python.exe"
PER_TEST_TIMEOUT_S = int(os.environ.get("SHIRO_SUITE_TIMEOUT", "600"))
ONLY = os.environ.get("SHIRO_SUITE_ONLY", "").strip()


def _set_priority(priority: int) -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.kernel32.SetPriorityClass(
            ctypes.windll.kernel32.GetCurrentProcess(), priority)
    except Exception:
        pass


def _below_normal() -> None:
    # 0x4000 = BELOW_NORMAL_PRIORITY_CLASS
    _set_priority(0x4000)


def main() -> int:
    _below_normal()
    HOLD.parent.mkdir(parents=True, exist_ok=True)
    HOLD.write_text("run_suite", encoding="utf-8")
    SUITE_LOCK.write_text(str(time.time()), encoding="utf-8")
    try:
        import shutil
        src_wal = ROOT / "data" / "journal" / "l5.wal"
        if src_wal.exists():
            shutil.copyfile(src_wal, WAL_SNAPSHOT)
    except OSError:
        pass
    print(f"[run_suite] hold={HOLD} lock={SUITE_LOCK}", flush=True)
    if ONLY:
        print(f"[run_suite] only={ONLY} timeout={PER_TEST_TIMEOUT_S}s",
              flush=True)
    ok = bad = 0
    failed = []
    t0 = time.time()
    try:
        files = sorted(TESTS.glob("test_*.py"))
        if ONLY:
            files = [f for f in files if ONLY in f.name]
        for f in files:
            print(f"[run_suite] RUN {f.name}", flush=True)            # 2026-11-29：test_no_senescence 是 20000 步 CPU 重测试。
            # 在 BELOW_NORMAL 下会被 live 进程饿到几分钟甚至卡死；单独跑 21s。
            # 只把这一个测试临时提到 NORMAL，其他测试仍低优先级护着她。
            heavy = f.name == "test_no_senescence.py"
            if heavy:
                _set_priority(0x20)
            try:
                exp_dir = ROOT / "data" / "exp"
                exp_dir.mkdir(parents=True, exist_ok=True)
                out_path = exp_dir / "_suite_stdout.tmp"
                err_path = exp_dir / "_suite_stderr.tmp"
                with out_path.open("wb") as out_fh, \
                        err_path.open("wb") as err_fh:
                    out = subprocess.run(
                        [str(PY), str(f)], cwd=str(ROOT),
                        stdout=out_fh, stderr=err_fh,
                        timeout=PER_TEST_TIMEOUT_S,
                        env={**os.environ, "PYTHONIOENCODING": "utf-8",
                             "PYTHONUTF8": "1",
                             "SHIRO_WAL": str(WAL_SNAPSHOT)})
                rc = out.returncode
                so = out_path.read_text(encoding="utf-8", errors="replace")
                se = err_path.read_text(encoding="utf-8", errors="replace")
                try:
                    out_path.unlink()
                    err_path.unlink()
                except OSError:
                    pass
            except subprocess.TimeoutExpired as e:
                rc = 124
                try:
                    so = out_path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    so = ""
                try:
                    se = err_path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    se = ""
                se += "\nTIMEOUT"
                try:
                    sys.path.insert(0, str(ROOT))
                    from tools.suite_snapshot import capture_timeout_snapshot
                    snap = capture_timeout_snapshot(
                        f.name, PER_TEST_TIMEOUT_S, "file_capture_timeout")
                    print(f"[run_suite] timeout snapshot: {snap}", flush=True)
                except Exception as snap_exc:  # noqa: BLE001
                    print(f"[run_suite] snapshot failed: {snap_exc}", flush=True)
            finally:
                if heavy:
                    _below_normal()
            if rc == 0:
                ok += 1
                print(f"[run_suite] PASS {f.name}", flush=True)
            else:
                bad += 1
                failed.append(f.name)
                print(f"[run_suite] FAIL {f.name} rc={rc}", flush=True)
                (ROOT / "data" / "exp").mkdir(parents=True, exist_ok=True)
                (ROOT / "data" / "exp" / f"suite_fail_{f.name}.txt").write_text(
                    so + "\n" + se, encoding="utf-8", errors="replace")
    finally:
        try:
            HOLD.unlink()
        except FileNotFoundError:
            pass
        try:
            SUITE_LOCK.unlink()
        except FileNotFoundError:
            pass
        try:
            WAL_SNAPSHOT.unlink()
        except FileNotFoundError:
            pass
    print(f"[run_suite] RESULT_OK={ok} RESULT_BAD={bad} in {time.time()-t0:.0f}s")
    if failed:
        print("FAILED:", ",".join(failed))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
