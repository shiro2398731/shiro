"""Stage H round 13: multi-seed mean/std for main methods."""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_sequential, run_shared_base_adapters  # noqa: E402
from tools.stage_h_capacity_forgetting import make_tasks  # noqa: E402

ORDER = ["LCQMC", "AFQMC", "ChnSentiCorp"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="12288,49152")
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--methods", default="shared,dedicated,adapters_fp16,adapters_int8")
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_seed_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for seed in [int(x) for x in a.seeds.split(",")]:
            for method in a.methods.split(","):
                if method in ("shared", "dedicated"):
                    r = run_sequential(tasks, ORDER, budget, mode=method, epochs=a.epochs,
                                       lr=a.lr, seed=seed)
                else:
                    q = "fp16" if method.endswith("fp16") else "int8"
                    r = run_shared_base_adapters(tasks, ORDER, budget, adapter_k=a.k, epochs=a.epochs,
                                                 lr=a.lr, seed=seed, adapter_quant=q, base_quant=q)
                r["experiment"] = method
                r["seed_value"] = seed
                results.append(r)
            print("done", budget, seed, flush=True)
    # summary mean/std across seeds
    import collections
    groups = collections.defaultdict(list)
    for r in results:
        groups[(r["total_budget_slots"], r["experiment"])].append(r)
    summary = []
    for (budget, method), rs in sorted(groups.items()):
        avgs = [sum(r["final"][t]["acc"] for t in ORDER) / 3 for r in rs]
        bals = [sum(r["final"][t]["bal_acc"] for t in ORDER) / 3 for r in rs]
        drops = [max(r["forgetting"][t]["acc_drop"] for t in ORDER) for r in rs]
        row = {"budget": budget, "method": method, "seeds": len(rs),
               "avg_acc_mean": statistics.mean(avgs),
               "avg_acc_std": statistics.stdev(avgs) if len(avgs) > 1 else 0.0,
               "avg_bal_mean": statistics.mean(bals),
               "avg_bal_std": statistics.stdev(bals) if len(bals) > 1 else 0.0,
               "maxdrop_mean": statistics.mean(drops),
               "maxdrop_std": statistics.stdev(drops) if len(drops) > 1 else 0.0,
               "bytes": rs[0]["memory_bytes"]}
        summary.append(row)
        print(f"BUDGET {budget} {method:14s} acc={row['avg_acc_mean']:.4f}±{row['avg_acc_std']:.4f} "
              f"bal={row['avg_bal_mean']:.4f}±{row['avg_bal_std']:.4f} "
              f"maxdrop={row['maxdrop_mean']:.4f}±{row['maxdrop_std']:.4f} bytes={row['bytes']}", flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"k": a.k, "epochs": a.epochs, "lr": a.lr,
                                                           "order": ORDER, "n_train": 3000,
                                                           "methods": a.methods,
                                                           "n_dev": 776, "seeds": a.seeds},
                                                 "summary": summary, "results": results},
                                                ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
