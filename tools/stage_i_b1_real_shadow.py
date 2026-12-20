"""B1 patched recorder on all real live member-bearing regions (temp copy only)."""
from __future__ import annotations

import collections
import importlib.util
import json
import pathlib
import pickle
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src/common/external_memory.py"
PATCH = ROOT / "docs/2026-12-20_stage_i_b1_candidate.patch"


def load_module(path):
    spec = importlib.util.spec_from_file_location("external_memory_b1_real", str(path))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


class Dummy:
    pass


def main():
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        target = td / "src/common/external_memory.py"; target.parent.mkdir(parents=True)
        shutil.copy2(SRC, target)
        patch = td / "b1.patch"; shutil.copy2(PATCH, patch)
        r = subprocess.run(["git", "apply", "--ignore-space-change", "--unsafe-paths", str(patch)],
                           cwd=td, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("git apply failed: " + r.stderr)
        mod = load_module(target)
        l5 = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
        shutil.copy2(ROOT / "data/state/l5.pkl", l5)
        payload = pickle.loads(l5.read_bytes())
        out = td / "folded_b1_real.jsonl"
        em = mod.ExternalMemory(out)
        n = 0; samples_total = 0
        for a in payload["attractors"]:
            mem = a.get("members")
            if not mem:
                continue
            obj = Dummy()
            obj.uid = a.get("uid"); obj._assigned = a.get("_assigned"); obj.amp = a.get("amp")
            obj._born_step = a.get("_born_step"); obj._last_seen_step = a.get("_last_seen_step")
            obj._decay_factor = a.get("_decay_factor"); obj.born_t = a.get("born_t")
            obj.mu = np.asarray(a["mu"], dtype=float); obj.scale = a.get("scale")
            obj._peak_surprise = float(a.get("_peak_surprise", 0.0))
            obj.members = collections.deque([np.asarray(m, dtype=float) for m in mem], maxlen=64)
            em.append(obj, "shadow"); n += 1; samples_total += len(mem)
        em.flush(); em.close()
        rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]
        peaks = sum(r.get("_peak_surprise") is not None for r in rows)
        mem_counts = [r.get("member_count", 0) for r in rows]
        samples = [r.get("member_samples", 0) for r in rows]
        cap_ok = all(len(r.get("members") or []) <= 4 for r in rows)
        # read via patched module too
        em2 = mod.ExternalMemory(out); nread = sum(1 for _ in em2.read()); em2.close()
        print(json.dumps({
            "appended_regions": n, "read_rows": nread, "jsonl_bytes": out.stat().st_size,
            "jsonl_MB": out.stat().st_size / (1024 * 1024), "mean_bytes_per_record": out.stat().st_size / max(1, len(rows)),
            "peak_present": peaks, "members_nonempty": sum(c > 0 for c in mem_counts),
            "max_member_count": max(mem_counts), "mean_member_count": sum(mem_counts) / max(1, len(rows)),
            "max_member_samples": max(samples), "samples_total": samples_total,
            "cap4_ok": cap_ok, "schema_versions": sorted({r.get("schema_version") for r in rows}),
            "repo_module_modified": False,
        }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
