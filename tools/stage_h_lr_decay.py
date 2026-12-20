"""Stage H round 18: learning-rate decay across tasks for a shared head."""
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="12288,49152")
    ap.add_argument("--decays", default="0.5,0.25,0.1")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_lr_decay_results.json"))
    ap.add_argument("--baseline", default=str(ROOT / "data/experiments/stage_h_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    base = json.loads(pathlib.Path(a.baseline).read_text(encoding="utf-8"))["results"]
    ctrl = {(r["total_budget_slots"], r["mode"]): r for r in base}
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for decay in [float(x) for x in a.decays.split(",")]:
            r = run_sequential(tasks, ORDER, budget, mode="shared", epochs=a.epochs,
                               lr=a.lr, seed=42, task_lr_decay=decay)
            results.append(r)
            acc = [r["final"][t]["acc"] for t in ORDER]
            drop = [r["forgetting"][t]["acc_drop"] for t in ORDER]
            print(f"\n=== budget={budget} task_lr_decay={decay} ===")
            print(f"  avgacc={sum(acc)/3:.4f} acc={[round(x,3) for x in acc]} "
                  f"drop={[round(x,3) for x in drop]} lrs={[round(a.lr * decay**i,4) for i in range(3)]}",
                  flush=True)
        for mode in ("shared", "dedicated"):
            c = ctrl[(budget, mode)]
            print(f"  control {mode}: avg={sum(c['final'][t]['acc'] for t in ORDER)/3:.4f} "
                  f"maxdrop={max(c['forgetting'][t]['acc_drop'] for t in ORDER):.3f}")
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"epochs": a.epochs, "lr": a.lr,
                                                           "seed": 42, "order": ORDER,
                                                           "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
