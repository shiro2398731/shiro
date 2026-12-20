"""Stage H round 3: fixed-update-budget replay and old-weight protection.

Usage:
  python tools/stage_h_fixed_protection.py --exp fixed
  python tools/stage_h_fixed_protection.py --exp protect --budgets 12288 --lambdas 1,10,100
  python tools/stage_h_fixed_protection.py --exp protect
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_sequential  # noqa: E402
from tools.stage_h_capacity_forgetting import make_tasks  # noqa: E402

ORDER = ["LCQMC", "AFQMC", "ChnSentiCorp"]


def summary_line(r):
    acc = [r["final"][t]["acc"] for t in ORDER]
    bal = [r["final"][t]["bal_acc"] for t in ORDER]
    drop = [r["forgetting"][t]["acc_drop"] for t in ORDER]
    return (f"acc_avg={sum(acc)/3:.4f} bal_avg={sum(bal)/3:.4f} "
            f"maxdrop={max(drop):.3f} acc={[round(x,3) for x in acc]} "
            f"drop={[round(x,3) for x in drop]} bytes={r['total_memory_bytes']} upd={r['total_updates']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", choices=["fixed", "protect", "all"], default="fixed")
    ap.add_argument("--budgets", default="3072,12288,49152")
    ap.add_argument("--ratios", default="0.1,0.25,0.5")
    ap.add_argument("--lambdas", default="1,10,100")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out-dir", default=str(ROOT / "data/experiments"))
    a = ap.parse_args()
    tasks = make_tasks()
    out_dir = pathlib.Path(a.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    exps = ["fixed", "protect"] if a.exp == "all" else [a.exp]
    for exp in exps:
        results = []
        for budget in [int(x) for x in a.budgets.split(",")]:
            if exp == "fixed":
                for ratio in [float(x) for x in a.ratios.split(",")]:
                    r = run_sequential(tasks, ORDER, budget, mode="shared", epochs=a.epochs, lr=a.lr,
                                       seed=42, replay_ratio=ratio, fixed_update=True)
                    r["experiment"] = "fixed_update_replay"
                    results.append(r)
                    print(f"\n=== FIXED budget={budget} ratio={ratio} ===\n ", summary_line(r), flush=True)
            else:
                r = run_sequential(tasks, ORDER, budget, mode="shared", epochs=a.epochs, lr=a.lr,
                                   seed=42, protect_mode="freeze")
                r["experiment"] = "protect_freeze"
                results.append(r)
                print(f"\n=== PROTECT freeze budget={budget} ===\n ", summary_line(r), flush=True)
                for lam in [float(x) for x in a.lambdas.split(",")]:
                    r = run_sequential(tasks, ORDER, budget, mode="shared", epochs=a.epochs, lr=a.lr,
                                       seed=42, protect_mode="l2", protect_lambda=lam)
                    r["experiment"] = "protect_l2"
                    results.append(r)
                    print(f"\n=== PROTECT l2 budget={budget} lambda={lam} ===\n ", summary_line(r), flush=True)
        name = "stage_h_fixed_replay_results.json" if exp == "fixed" else "stage_h_protection_results.json"
        (out_dir / name).write_text(json.dumps({"config": {"epochs": a.epochs, "lr": a.lr, "seed": 42,
                                                            "order": ORDER, "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
        print("saved", out_dir / name)


if __name__ == "__main__":
    main()
