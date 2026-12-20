"""Validate the unapplied B1 patch in an isolated temp copy (never touches repo module)."""
from __future__ import annotations

import collections
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src/common/external_memory.py"
PATCH = ROOT / "docs/2026-12-20_stage_i_b1_candidate.patch"


def load_module(path):
    spec = importlib.util.spec_from_file_location("external_memory_candidate", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Dummy:
    pass


def make_dummy():
    a = Dummy()
    a.uid = 42; a._assigned = 3; a.amp = 0.5; a._born_step = 10; a._last_seen_step = 100
    a._decay_factor = 0.9; a.born_t = 1.0
    a.mu = np.arange(128, dtype=float); a.scale = 2.0
    a._peak_surprise = 0.75
    a.members = collections.deque([np.ones(128), np.zeros(128)], maxlen=64)
    return a


def main():
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        target = td / "src/common/external_memory.py"
        target.parent.mkdir(parents=True)
        shutil.copy2(SRC, target)
        patch = td / "b1.patch"
        shutil.copy2(PATCH, patch)
        r = subprocess.run(["git", "apply", "--ignore-space-change", "--unsafe-paths", str(patch)],
                           cwd=td, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("git apply failed: " + r.stderr)
        mod = load_module(target)
        em = mod.ExternalMemory(td / "folded_new.jsonl")
        em.append(make_dummy(), "fold_test"); em.close()
        lines = (td / "folded_new.jsonl").read_text(encoding="utf-8").splitlines()
        assert len(lines) == 1
        rec = json.loads(lines[0])
        assert rec.get("schema_version") == 2
        assert rec.get("_peak_surprise") == 0.75
        assert isinstance(rec.get("members"), list) and len(rec["members"]) == 2
        assert all(isinstance(row, list) and len(row) == 128 for row in rec["members"])
        # 8 members -> medoid+farthest diverse cap to 4
        big = make_dummy()
        big.uid = 43
        big.members = collections.deque([np.full(128, float(j)) for j in range(8)], maxlen=64)
        em.append(big, "fold_test"); em.close()
        rec2 = json.loads((td / "folded_new.jsonl").read_text(encoding="utf-8").splitlines()[1])
        assert len(rec2["members"]) == 4
        assert rec2["member_count"] == 4 and rec2["member_samples"] == 8
        assert rec2["member_sampling"] == "diverse_top4"
        # old records remain readable alongside new ones
        with (td / "folded_new.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"uid": 7, "mu": [1, 2, 3]}, ensure_ascii=False) + "\n")
        em2 = mod.ExternalMemory(td / "folded_new.jsonl")
        rows = list(em2.read()); em2.close()
        assert len(rows) == 3 and rows[2]["uid"] == 7 and "members" not in rows[2]
        # baseline original module demonstrates the bug being fixed
        orig = load_module(SRC)
        em0 = orig.ExternalMemory(td / "folded_old.jsonl")
        em0.append(make_dummy(), "fold_test"); em0.close()
        oldrec = json.loads((td / "folded_old.jsonl").read_text(encoding="utf-8").splitlines()[0])
        print(json.dumps({
            "patched_ok": True, "schema_version": rec.get("schema_version"),
            "peak_saved_patched": "_peak_surprise" in rec,
            "members_type_patched": type(rec.get("members")).__name__,
            "members_count_patched": len(rec.get("members") or []),
            "eight_members_capped_to": len(rec2["members"]),
            "member_samples": rec2.get("member_samples"),
            "old_record_readable_alongside": True,
            "baseline_original_has_peak": "_peak_surprise" in oldrec,
            "baseline_original_members": type(oldrec.get("members")).__name__,
            "patched_file_used": "temp copy only; repo module not modified",
        }, ensure_ascii=False, indent=2))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
