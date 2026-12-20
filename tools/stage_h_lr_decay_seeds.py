"""Stage H round 19: multi-seed check of task lr decay for pure shared head."""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_sequential  # noqa: E402
from tools.stage_h_capacity_forgetting import make_tasks  # noqa: E402

ORDER = ["LCQMC", "AFQMC", "ChnSentiCorp"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="12288,49152")
    ap.add_argument("--decays", default="0.25,0.5")
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_lr_decay_seed_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for decay in [float(x) for x in a.decays.split(",")]:
            for seed in [int(x) for x in a.seeds.split(",")]:
                r = run_sequential(tasks, ORDER, budget, mode="shared", epochs=a.epochs,
                                   lr=a.lr, seed=seed, task_lr_decay=decay)
                r["decay"] = decay; r["seed_value"] = seed
                results.append(r)
            print("done", budget, decay, flush=True)
    groups = collections.defaultdict(list)
    for r in results:
        groups[(r["total_budget_slots"], r["decay"])].append(r)
    summary = []
    for (budget, decay), rs in sorted(groups.items()):
        avgs = [sum(r["final"][t]["acc"] for t in ORDER) / 3 for r in rs]
        bals = [sum(r["final"][t]["bal_acc"] for t in ORDER) / 3 for r in rs]
        drops = [max(r["forgetting"][t]["acc_drop"] for t in ORDER) for r in rs]
        row = {"budget": budget, "decay": decay, "seeds": len(rs),
               "avg_acc_mean": statistics.mean(avgs), "avg_acc_std": statistics.stdev(avgs),
               "avg_bal_mean": statistics.mean(bals), "avg_bal_std": statistics.stdev(bals),
               "maxdrop_mean": statistics.mean(drops), "maxdrop_std": statistics.stdev(drops),
               "bytes": rs[0]["memory_bytes"]}
        summary.append(row)
        print(f"B{budget} decay={decay} acc={row['avg_acc_mean']:.4f}±{row['avg_acc_std']:.4f} "
              f"bal={row['avg_bal_mean']:.4f}±{row['avg_bal_std']:.4f} "
              f"maxdrop={row['maxdrop_mean']:.4f}±{row['maxdrop_std']:.4f}", flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"epochs": a.epochs, "lr": a.lr,
                                                           "order": ORDER, "n_train": 3000,
                                                           "n_dev": 776, "seeds": a.seeds},
                                                 "summary": summary, "results": results},
                                                ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
