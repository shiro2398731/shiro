"""Stage I: fp16 quantization effect on compact shadow record recall/size (temp l5)."""
from __future__ import annotations

import base64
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

OUT = ROOT / "data/experiments/stage_i_compact_quantization_results.json"


def eval_scores(S, own):
    order = np.argsort(S, axis=1)
    d1 = S[np.arange(len(own)), order[:, 0]]
    d2 = S[np.arange(len(own)), order[:, 1]]
    correct = order[:, 0] == own
    ratio = d2 / np.maximum(d1, 1e-12)
    gating = []
    for t in (1.0, 1.5, 2.0):
        mask = ratio >= t; n = int(mask.sum()); c = int((correct & mask).sum())
        gating.append({"threshold": t, "coverage": n / len(own),
                       "precision": c / n if n else None, "wrong": int((~correct & mask).sum())})
    return {"top1": float(correct.mean()),
            "top5": float(np.mean([own[i] in order[i, :5] for i in range(len(own))])),
            "gating": gating}


def main():
    tmp = pathlib.Path(tempfile.mkdtemp()) / "l5.pkl"
    shutil.copy2(ROOT / "data/state/l5.pkl", tmp)
    payload = pickle.loads(tmp.read_bytes())
    rng = np.random.default_rng(777)
    recs = []; holds = []
    for a in payload["attractors"]:
        mem = a.get("members")
        if not mem:
            continue
        arr = np.asarray(mem, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            continue
        perm = rng.permutation(len(arr))
        hold = arr[perm[0]]
        pool = arr[perm[1:]]
        rec = complete_region_record(a)
        rep = select_diverse_members(pool.tolist(), 2)
        rep_arr = np.asarray(rep, dtype=float)
        recs.append((np.asarray(rec["mu"], dtype=float), rep_arr, float(rec.get("scale", 0.0))))
        holds.append(hold)
    Q = np.asarray(holds, dtype=float)
    out = {"queries": len(Q), "variants": {}, "notes": "fp16 simulated; scoring uses dequantized float64 arrays"}
    # variants: absolute fp16 is unsafe at live magnitudes (max ~52k, fp16 step 32);
    # offsets relative to mu are tiny, so fp16_offsets keeps mu in fp32.
    def quantize_storage(mu, reps, mode):
        if mode == "fp64":
            return mu, reps, mu.nbytes + reps.nbytes + 8
        if mode == "fp32":
            m = mu.astype(np.float32).astype(float)
            r = reps.astype(np.float32).astype(float)
            return m, r, mu.astype(np.float32).nbytes + reps.astype(np.float32).nbytes + 4
        if mode == "fp16_offsets":
            m = mu.astype(np.float32).astype(float)
            off = (reps - mu).astype(np.float16)
            r = (m[None, :] + off.astype(float))
            return m, r, mu.astype(np.float32).nbytes + off.nbytes
        if mode == "fp16_abs":
            m = mu.astype(np.float16).astype(float)
            r = reps.astype(np.float16).astype(float)
            return m, r, mu.astype(np.float16).nbytes + reps.astype(np.float16).nbytes
        raise ValueError(mode)

    out["offset_absmax"] = float(max(np.abs(reps - mu).max() for mu, reps, _ in recs))
    for name in ("fp64", "fp32", "fp16_offsets", "fp16_abs"):
        S = np.empty((len(Q), len(recs)), dtype=float)
        bin_bytes = 0
        for j, (mu, reps, scale) in enumerate(recs):
            m, r, nbytes = quantize_storage(mu, reps, name)
            bin_bytes += nbytes
            S[:, j] = np.sqrt(((Q[:, None, :] - r[None, :, :]) ** 2).sum(2)).min(1)
        ev = eval_scores(S, np.arange(len(Q)))
        out["variants"][name] = {**ev, "payload_binary_bytes": bin_bytes,
                                 "mean_payload_bytes_per_record": bin_bytes / len(recs),
                                 "payload_b64_bytes": int(bin_bytes * 4 / 3)}
        print(name, {k: round(v, 4) if isinstance(v, float) else v for k, v in out["variants"][name].items() if k != "gating"})
        print("   gating", ev["gating"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", OUT)


if __name__ == "__main__":
    main()
