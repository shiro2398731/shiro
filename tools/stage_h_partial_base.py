"""Stage H round 6: partially unfrozen shared base + sparse adapters."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_shared_base_adapters  # noqa: E402
from tools.stage_h_capacity_forgetting import make_tasks  # noqa: E402

ORDER = ["LCQMC", "AFQMC", "ChnSentiCorp"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="3072,12288,49152")
    ap.add_argument("--ratios", default="0,0.01,0.05,0.1,0.25")
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_partial_base_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for ratio in [float(x) for x in a.ratios.split(",")]:
            r = run_shared_base_adapters(tasks, ORDER, budget, adapter_k=a.k, epochs=a.epochs,
                                         lr=a.lr, seed=42, base_lr_ratio=ratio)
            results.append(r)
            acc = [r["final"][t]["acc"] for t in ORDER]
            bal = [r["final"][t]["bal_acc"] for t in ORDER]
            drop = [r["forgetting"][t]["acc_drop"] for t in ORDER]
            print(f"\n=== budget={budget} base_lr_ratio={ratio} bytes={r['total_memory_bytes']} ===")
            print(f"  avgacc={sum(acc)/3:.4f} avgbal={sum(bal)/3:.4f} "
                  f"acc={[round(x,3) for x in acc]} dropAcc={[round(x,3) for x in drop]} "
                  f"dropBal={[round(r['forgetting'][t]['bal_acc_drop'],3) for t in ORDER]}", flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"k": a.k, "epochs": a.epochs, "lr": a.lr,
                                                           "seed": 42, "order": ORDER,
                                                           "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
