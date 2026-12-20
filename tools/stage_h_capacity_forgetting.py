"""Stage H baseline: shared-capacity vs dedicated heads, sequential forgetting.

Real internal tasks, same hashed-char logistic head family, no LLM:
  A = LCQMC paraphrase, B = AFQMC paraphrase, C = ChnSentiCorp sentiment.
Frozen test100 sets are NOT used here; dev slices only (first 776 rows each).
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_sequential  # noqa: E402
from tools.continual_bench import afqmc, lcqmc  # noqa: E402

N_TRAIN = 3000
N_DEV = 776
EPOCHS = 3
LR = 0.08


def make_tasks():
    lc_tr = lcqmc("train", N_TRAIN)
    lc_dv = lcqmc("dev", N_DEV)
    af_tr = afqmc("train", N_TRAIN)
    af_dv = afqmc("dev", N_DEV)
    rows = []
    with (ROOT / "data/eval/sentiment/chnsenticorp.csv").open(encoding="utf-8", errors="ignore") as fh:
        for r in csv.DictReader(fh):
            rows.append((r["review"], int(r["label"])))
    random.Random(42).shuffle(rows)
    n = len(rows)
    ch_tr = [(x, "", y) for x, y in rows[2 * (n // 10):2 * (n // 10) + N_TRAIN]]
    ch_dv = [(x, "", y) for x, y in rows[n // 10:2 * (n // 10)][:N_DEV]]
    return {
        "LCQMC": {"train": lc_tr, "dev": lc_dv},
        "AFQMC": {"train": af_tr, "dev": af_dv},
        "ChnSentiCorp": {"train": ch_tr, "dev": ch_dv},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="3072,12288,49152")
    ap.add_argument("--epochs", type=int, default=EPOCHS)
    ap.add_argument("--lr", type=float, default=LR)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    order = ["LCQMC", "AFQMC", "ChnSentiCorp"]
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for mode in ("shared", "dedicated"):
            r = run_sequential(tasks, order, budget, mode=mode, epochs=a.epochs, lr=a.lr, seed=42)
            results.append(r)
            print(f"\n=== budget={budget} mode={mode} bytes={r['memory_bytes']} epoch={a.epochs} ===")
            for t in order:
                f = r["forgetting"][t]
                ev = r["final"][t]
                print(f"  {t:12s} final acc={ev['acc']:.3f} bal={ev['bal_acc']:.3f} "
                      f"drop acc={f['acc_drop']:+.3f} bal={f['bal_acc_drop']:+.3f}")
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"n_train": N_TRAIN, "n_dev": N_DEV,
                                                           "epochs": a.epochs, "lr": a.lr,
                                                           "order": order, "seed": 42},
                                                 "tasks": {k: {"n_train": len(v["train"]), "n_dev": len(v["dev"])}
                                                           for k, v in tasks.items()},
                                                 "results": results}, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
