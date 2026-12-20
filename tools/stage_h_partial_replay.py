"""Stage H round 7: partially unfrozen base + fixed-budget old-task replay."""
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
    ap.add_argument("--base-ratios", default="0.1,0.25")
    ap.add_argument("--replay-ratios", default="0.25,0.5")
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_partial_replay_results.json"))
    ap.add_argument("--update-old-adapters", action="store_true")
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for br in [float(x) for x in a.base_ratios.split(",")]:
            for rr in [float(x) for x in a.replay_ratios.split(",")]:
                r = run_shared_base_adapters(tasks, ORDER, budget, adapter_k=a.k, epochs=a.epochs,
                                             lr=a.lr, seed=42, base_lr_ratio=br, replay_ratio=rr,
                                             replay_old_adapters=a.update_old_adapters)
                results.append(r)
                acc = [r["final"][t]["acc"] for t in ORDER]
                bal = [r["final"][t]["bal_acc"] for t in ORDER]
                drop = [r["forgetting"][t]["acc_drop"] for t in ORDER]
                print(f"\n=== budget={budget} base_lr={br} replay={rr} "
                      f"bytes={r['total_memory_bytes']} (replay={r['replay_buffer_bytes']}) ===")
                print(f"  avgacc={sum(acc)/3:.4f} avgbal={sum(bal)/3:.4f} "
                      f"acc={[round(x,3) for x in acc]} dropAcc={[round(x,3) for x in drop]} "
                      f"updates={r['total_updates']}", flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"k": a.k, "epochs": a.epochs, "lr": a.lr,
                                                           "seed": 42, "order": ORDER,
                                                           "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
