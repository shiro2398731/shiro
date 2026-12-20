"""Stage H round 5: task-order robustness for frozen base + sparse adapters."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_sequential, run_shared_base_adapters  # noqa: E402
from tools.stage_h_capacity_forgetting import make_tasks  # noqa: E402

ORDERS = {
    "paraphrase_then_senti": ["LCQMC", "AFQMC", "ChnSentiCorp"],
    "senti_then_paraphrase": ["ChnSentiCorp", "AFQMC", "LCQMC"],
    "afqmc_then_lcqmc_senti": ["AFQMC", "LCQMC", "ChnSentiCorp"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="12288,49152")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_order_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for order_name, order in ORDERS.items():
        for budget in [int(x) for x in a.budgets.split(",")]:
            # adapter route
            r = run_shared_base_adapters(tasks, order, budget, adapter_k=a.k,
                                         epochs=a.epochs, lr=a.lr, seed=42)
            r["order_name"] = order_name; r["experiment"] = "adapters"
            results.append(r)
            for mode in ("shared", "dedicated"):
                c = run_sequential(tasks, order, budget, mode=mode, epochs=a.epochs,
                                   lr=a.lr, seed=42)
                c["order_name"] = order_name; c["experiment"] = "control_" + mode
                results.append(c)
            print(f"\n=== {order_name} budget={budget} ===")
            for r in results[-3:]:
                acc = [r["final"][t]["acc"] for t in order]
                bal = [r["final"][t]["bal_acc"] for t in order]
                drop = [r["forgetting"][t]["acc_drop"] for t in order]
                print(f"  {r['experiment']:12s} avgacc={sum(acc)/3:.4f} avgbal={sum(bal)/3:.4f} "
                      f"bytes={r['memory_bytes']} acc={[round(x,3) for x in acc]} "
                      f"maxdrop={max(drop):.3f}")
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"epochs": a.epochs, "lr": a.lr,
                                                           "seed": 42, "k": a.k,
                                                           "n_train": 3000, "n_dev": 776,
                                                           "orders": ORDERS},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
