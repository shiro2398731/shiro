"""Stage H round 17: multi-seed task-order robustness for fp16 adapters."""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_shared_base_adapters  # noqa: E402
from tools.stage_h_capacity_forgetting import make_tasks  # noqa: E402
from tools.stage_h_order import ORDERS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="12288,49152")
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_order_seed_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for order_name, order in ORDERS.items():
        for budget in [int(x) for x in a.budgets.split(",")]:
            for seed in [int(x) for x in a.seeds.split(",")]:
                r = run_shared_base_adapters(tasks, order, budget, adapter_k=a.k, epochs=a.epochs,
                                             lr=a.lr, seed=seed, adapter_quant="fp16",
                                             base_quant="fp16")
                r["order_name"] = order_name; r["seed_value"] = seed
                results.append(r)
            print("done", order_name, budget, flush=True)
    groups = collections.defaultdict(list)
    for r in results:
        groups[(r["order_name"], r["total_budget_slots"])].append(r)
    summary = []
    for (order_name, budget), rs in sorted(groups.items()):
        order = rs[0]["order"]
        avgs = [sum(r["final"][t]["acc"] for t in order) / 3 for r in rs]
        bals = [sum(r["final"][t]["bal_acc"] for t in order) / 3 for r in rs]
        drops = [max(r["forgetting"][t]["acc_drop"] for t in order) for r in rs]
        row = {"order_name": order_name, "order": order, "budget": budget, "seeds": len(rs),
               "avg_acc_mean": statistics.mean(avgs), "avg_acc_std": statistics.stdev(avgs),
               "avg_bal_mean": statistics.mean(bals), "avg_bal_std": statistics.stdev(bals),
               "maxdrop_mean": statistics.mean(drops), "maxdrop_std": statistics.stdev(drops),
               "bytes": rs[0]["memory_bytes"]}
        summary.append(row)
        print(f"{order_name:24s} B{budget} acc={row['avg_acc_mean']:.4f}±{row['avg_acc_std']:.4f} "
              f"bal={row['avg_bal_mean']:.4f}±{row['avg_bal_std']:.4f} "
              f"drop={row['maxdrop_mean']:.4f}±{row['maxdrop_std']:.4f} bytes={row['bytes']}", flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"k": a.k, "epochs": a.epochs, "lr": a.lr,
                                                           "orders": ORDERS, "n_train": 3000,
                                                           "n_dev": 776, "seeds": a.seeds},
                                                 "summary": summary, "results": results},
                                                ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
