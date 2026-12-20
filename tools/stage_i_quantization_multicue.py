"""Stage I: k=4 multi-cue recall with quantized stored representative members."""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.memory_research import complete_region_record, select_diverse_members  # noqa: E402

OUT = ROOT / "data/experiments/stage_i_quantization_multicue_results.json"


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    payload = pickle.loads(tmp.read_bytes())
    rng = np.random.default_rng(123)
    recs = []  # (mu, reps, queries)
    for a in payload["attractors"]:
        mem = a.get("members")
        if not mem:
            continue
        arr = np.asarray(mem, dtype=float)
        if arr.ndim != 2 or len(arr) < 8:
            continue
        perm = rng.permutation(len(arr))
        qs = arr[perm[:4]]
        pool = arr[perm[4:]]
        if len(pool) < 4:
            continue
        rec = complete_region_record(a)
        reps = np.asarray(select_diverse_members(pool.tolist(), 4), dtype=float)
        recs.append((np.asarray(rec["mu"], dtype=float), reps, qs))
    n = len(recs)
    out = {"eligible_regions": n, "k_cues": 4, "stored_reps": 4, "variants": {}}

    def transform(mu, reps, mode):
        if mode == "fp64":
            return mu, reps, mu.nbytes + reps.nbytes + 8
        if mode == "fp32":
            return mu.astype(np.float32).astype(float), reps.astype(np.float32).astype(float), mu.astype(np.float32).nbytes + reps.astype(np.float32).nbytes + 4
        if mode == "fp16_offsets":
            m = mu.astype(np.float32).astype(float)
            off = (reps - mu).astype(np.float16)
            return m, m[None, :] + off.astype(float), mu.astype(np.float32).nbytes + off.nbytes
        raise ValueError(mode)

    for mode in ("fp64", "fp32", "fp16_offsets"):
        S = np.zeros((n, n), dtype=float)  # n queries (each query group) x n records
        total_bytes = 0
        transformed = []
        for mu, reps, _ in recs:
            m, r, nb = transform(mu, reps, mode)
            transformed.append(r); total_bytes += nb
        # each region's 4-cue query group score vs each record's reps: average over
        # cues of min distance from that cue to the record's stored reps.
        for i, (_, _, qs_i) in enumerate(recs):
            for j, r in enumerate(transformed):
                d = np.sqrt(((qs_i[:, None, :] - r[None, :, :]) ** 2).sum(2)).min(1)
                S[i, j] = float(d.mean())
        order = np.argsort(S, axis=1)
        d1 = S[np.arange(n), order[:, 0]]
        d2 = S[np.arange(n), order[:, 1]]
        correct = order[:, 0] == np.arange(n)
        ratio = d2 / np.maximum(d1, 1e-12)
        gating = []
        for t in (1.0, 1.5, 2.0):
            mask = ratio >= t; ans = int(mask.sum()); c = int((correct & mask).sum())
            gating.append({"threshold": t, "coverage": ans / n, "precision": c / ans if ans else None,
                           "wrong": int((~correct & mask).sum())})
        out["variants"][mode] = {"top1": float(correct.mean()),
                                 "top5": float(np.mean([i in order[i, :5] for i in range(n)])),
                                 "gating": gating, "payload_binary_bytes": total_bytes,
                                 "mean_bytes_per_record": total_bytes / n,
                                 "payload_b64_bytes": int(total_bytes * 4 / 3)}
        print(mode, "top1", round(out["variants"][mode]["top1"], 4),
              "gating", gating, "bytes/rec", round(total_bytes / n, 1), flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", OUT)


if __name__ == "__main__":
    main()
