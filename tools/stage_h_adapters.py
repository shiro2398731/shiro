"""Stage H round 4: frozen shared base + per-task sparse residual adapters."""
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
    ap.add_argument("--ks", default="256,1024,4096")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_adapter_results.json"))
    ap.add_argument("--baseline", default=str(ROOT / "data/experiments/stage_h_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    base = json.loads(pathlib.Path(a.baseline).read_text(encoding="utf-8"))
    controls = {r["total_budget_slots"]: {m: r for m in ("shared", "dedicated")
                                         for r in base["results"] if r["mode"] == m}
                for r in base["results"]}
    # simpler control map
    ctrl = {}
    for r in base["results"]:
        ctrl[(r["total_budget_slots"], r["mode"])] = r
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for k in [int(x) for x in a.ks.split(",")]:
            r = run_shared_base_adapters(tasks, ORDER, budget, adapter_k=k, epochs=a.epochs,
                                         lr=a.lr, seed=42)
            results.append(r)
            acc = [r["final"][t]["acc"] for t in ORDER]
            bal = [r["final"][t]["bal_acc"] for t in ORDER]
            print(f"\n=== budget={budget} adapter_k={k} bytes={r['total_memory_bytes']} "
                  f"(adapter={r['adapter_bytes']}) ===")
            print(f"  acc_avg={sum(acc)/3:.4f} bal_avg={sum(bal)/3:.4f} "
                  f"acc={[round(x,3) for x in acc]} drop=0(all by construction)")
            for mode in ("shared", "dedicated"):
                c = ctrl[(budget, mode)]
                print(f"  control {mode:9s} bytes={c['memory_bytes']} acc_avg="
                      f"{sum(c['final'][t]['acc'] for t in ORDER)/3:.4f}")
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"epochs": a.epochs, "lr": a.lr,
                                                           "seed": 42, "order": ORDER,
                                                           "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
