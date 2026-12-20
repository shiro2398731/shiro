"""Stage H round 2: shared head + small replay buffer of old training rows."""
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
    ap.add_argument("--budgets", default="3072,12288,49152")
    ap.add_argument("--ratios", default="0.1,0.25,0.5")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_replay_results.json"))
    ap.add_argument("--baseline", default=str(ROOT / "data/experiments/stage_h_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    base = json.loads(pathlib.Path(a.baseline).read_text(encoding="utf-8"))
    base_shared = {r["total_budget_slots"]: r for r in base["results"] if r["mode"] == "shared"}
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for ratio in [float(x) for x in a.ratios.split(",")]:
            r = run_sequential(tasks, ORDER, budget, mode="shared", epochs=a.epochs,
                               lr=a.lr, seed=42, replay_ratio=ratio)
            b = base_shared.get(budget)
            results.append({"baseline_shared": b, **r})
            print(f"\n=== budget={budget} shared replay_ratio={ratio} ===")
            print("  weights_bytes", r["memory_bytes"], "replay_rows", r["replay_buffer_rows"],
                  "replay_bytes", r["replay_buffer_bytes"], "updates", r["total_updates"])
            for t in ORDER:
                f = r["forgetting"][t]; ev = r["final"][t]
                print(f"  {t:12s} acc={ev['acc']:.3f} bal={ev['bal_acc']:.3f} "
                      f"drop_acc={f['acc_drop']:+.3f} drop_bal={f['bal_acc_drop']:+.3f}")
            if b is not None:
                bo = b["forgetting"]; bf = b["final"]
                print("  baseline drop_max", max(bo[t]["acc_drop"] for t in ORDER),
                      "acc", [round(bf[t]["acc"], 3) for t in ORDER])
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"epochs": a.epochs, "lr": a.lr,
                                                           "seed": 42, "order": ORDER,
                                                           "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
