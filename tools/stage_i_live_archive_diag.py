"""Stage I read-only diagnostics on her actual l5 archive and folded notebook.

Never writes l5.pkl / folded.jsonl; loads a temporary copy of l5.pkl only.
"""
from __future__ import annotations

import json
import pathlib
import pickle
import shutil
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
L5 = ROOT / "data/state/l5.pkl"
FOLDED = ROOT / "data/memory/folded.jsonl"
OUT = ROOT / "data/experiments/stage_i_live_archive_diag.json"
MIN_ASSIGN = 4


def read_live():
    tmpdir = pathlib.Path(tempfile.mkdtemp())
    p = tmpdir / "l5.pkl"
    shutil.copy2(L5, p)
    try:
        d = pickle.loads(p.read_bytes())
    finally:
        pass
    A = d["attractors"]
    now = int(d.get("total_steps", 0))
    return d, A, now


def curve_scores(A, now):
    est = []
    for a in A:
        n = int(a.get("_assigned", 0))
        if n < MIN_ASSIGN:
            continue
        life = max(now - int(a.get("_born_step", 0)), 1)
        est.append(life / n)
    tau_base = float(np.median(est)) if est else 1.0
    peaks = np.asarray([float(a.get("_peak_surprise", 0.0)) for a in A], dtype=float)
    peak_med = float(np.median(peaks)) if len(peaks) else 1.0
    if peak_med <= float(np.finfo(float).eps):
        mean_p = float(np.mean(peaks)) if len(peaks) else 0.0
        peak_med = mean_p if mean_p > float(np.finfo(float).eps) else 1.0
    rec, cur = [], []
    for a in A:
        dt = now - int(a.get("_last_seen_step", 0))
        tau = tau_base * (1.0 + float(a.get("_peak_surprise", 0.0)) / peak_med)
        rec.append(float(dt))
        cur.append(float(dt) / max(tau, float(np.finfo(float).eps)))
    return np.asarray(rec), np.asarray(cur), tau_base, peak_med, peaks


def folded_stats():
    n = 0; missing_peak = 0; reasons = {}
    with FOLDED.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line); n += 1
            reasons[r.get("reason")] = reasons.get(r.get("reason"), 0) + 1
            if r.get("_peak_surprise") is None:
                missing_peak += 1
    return {"rows": n, "missing_peak_surprise": missing_peak, "reasons": reasons}


def main():
    d, A, now = read_live()
    rec, cur, tau_base, peak_med, peaks = curve_scores(A, now)
    n = len(A)
    high_n = max(1, n // 10)
    high_idx = set(np.argsort(-peaks, kind="stable")[:high_n].tolist())
    peaks_positive = peaks[peaks > 0]
    diag = {
        "live_regions": n, "total_steps": now,
        "peak_present": sum(a.get("_peak_surprise") is not None for a in A),
        "peak_gt0": int((peaks > 0).sum()),
        "peak_min": float(peaks.min()), "peak_median": float(np.median(peaks)),
        "peak_median_positive": float(np.median(peaks_positive)) if len(peaks_positive) else None,
        "peak_max": float(peaks.max()), "tau_base": tau_base, "peak_median_used": peak_med,
        "assigned_ge4": int(sum(int(a.get("_assigned", 0)) >= MIN_ASSIGN for a in A)),
        "last_seen_zero": int(sum(int(a.get("_last_seen_step", 0)) <= 0 for a in A)),
        "dt_median": float(np.median(now - np.asarray([int(a.get("_last_seen_step", 0)) for a in A]))),
        "folded": folded_stats(),
        "budgets": {},
    }
    for frac in (0.8, 0.5, 0.25):
        keep = max(1, int(round(n * frac)))
        fold_n = n - keep
        rec_fold = set(np.argsort(-rec, kind="stable")[:fold_n].tolist())
        cur_fold = set(np.argsort(-cur, kind="stable")[:fold_n].tolist())
        rec_keep = set(range(n)) - rec_fold
        cur_keep = set(range(n)) - cur_fold
        diag["budgets"][str(frac)] = {
            "fold_n": fold_n, "keep_target": keep,
            "high_peak_n": high_n,
            "recency_high_retained": len(rec_keep & high_idx),
            "curve_high_retained": len(cur_keep & high_idx),
            "recency_folds_high_but_curve_keeps": len((rec_fold - cur_fold) & high_idx),
            "recency_vs_curve_fold_overlap": len(rec_fold & cur_fold),
        }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(diag, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(diag, ensure_ascii=False, indent=2))
    print("saved", OUT)


if __name__ == "__main__":
    main()
