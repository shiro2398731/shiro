"""Stage H: oracle pooled shared base (not a sequential/continual method)."""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import (  # noqa: E402
    HashHead, encode_dataset, evaluate_head, train_epoch,
)
from tools.stage_h_capacity_forgetting import make_tasks  # noqa: E402

ORDER = ["LCQMC", "AFQMC", "ChnSentiCorp"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="3072,12288,49152")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_oracle_pooled_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        pooled_rows = []
        for t in ORDER:
            pooled_rows.extend(tasks[t]["train"])
        pooled = encode_dataset(pooled_rows, budget)
        eval_enc = {t: encode_dataset(tasks[t]["dev"], budget) for t in ORDER}
        head = HashHead(budget)
        rng = random.Random(a.seed)
        for ep in range(a.epochs):
            train_epoch(head, pooled, rng, a.lr)
        final = {t: evaluate_head(head, eval_enc[t]) for t in ORDER}
        acc = [final[t]["acc"] for t in ORDER]
        bal = [final[t]["bal_acc"] for t in ORDER]
        r = {"mode": "oracle_pooled_base", "total_budget_slots": budget,
             "memory_bytes": head.nbytes(), "epochs": a.epochs, "lr": a.lr, "seed": a.seed,
             "order": ORDER, "counts": {t: len(tasks[t]["train"]) for t in ORDER},
             "final": final, "avg_acc": sum(acc) / len(acc), "avg_bal": sum(bal) / len(bal)}
        results.append(r)
        print(f"\n=== oracle pooled budget={budget} bytes={head.nbytes()} ===",
              flush=True)
        print("  acc", [round(x, 3) for x in acc], "avg", round(r["avg_acc"], 4),
              "bal_avg", round(r["avg_bal"], 4), flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
