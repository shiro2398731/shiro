"""Capture a process/CPU snapshot when a suite test times out."""
from __future__ import annotations

import json
import os
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "exp"


def _run_ps(command: str, timeout: float = 15.0) -> str:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout)
        return out.stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"snapshot_error:{type(exc).__name__}:{exc}"


def capture_timeout_snapshot(test_name: str, timeout_s: float,
                             reason: str = "timeout") -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    payload = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "test": test_name,
        "reason": reason,
        "timeout_s": timeout_s,
        "cpu_count": os.cpu_count(),
        "platform": platform.platform(),
        "python_processes": _run_ps(
            "Get-CimInstance Win32_Process | Where-Object {$_.Name -eq "
            "'python.exe'} | Select-Object ProcessId,ParentProcessId,"
            "CreationDate,CommandLine | ConvertTo-Json -Compress"),
        "cpu_load": _run_ps(
            "Get-CimInstance Win32_Processor | Select-Object LoadPercentage "
            "| ConvertTo-Json -Compress"),
        "python_cpu_threads": _run_ps(
            "Get-Process python -ErrorAction SilentlyContinue | "
            "Select-Object Id,CPU,Threads,WorkingSet64 | ConvertTo-Json "
            "-Compress"),
        "env": {k: v for k, v in os.environ.items()
                if k.startswith("SHIRO_")},
    }
    path = OUT / f"suite_timeout_{Path(test_name).stem}_{stamp}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return path


if __name__ == "__main__":
    print(capture_timeout_snapshot("manual", 0, "manual"))
