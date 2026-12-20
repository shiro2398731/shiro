"""Stage H round 23: hashed-bucket residual adapters pilot."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.bucket_adapters import run_shared_base_bucket_adapters  # noqa: E402
from tools.stage_h_capacity_forgetting import make_tasks  # noqa: E402

ORDER = ["LCQMC", "AFQMC", "ChnSentiCorp"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="3072,12288,49152")
    ap.add_argument("--ms", default="512,1024,2048,4096")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_bucket_adapter_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for m in [int(x) for x in a.ms.split(",")]:
            r = run_shared_base_bucket_adapters(tasks, ORDER, budget, adapter_m=m, epochs=a.epochs,
                                                lr=a.lr, seed=42, adapter_quant="fp16", base_quant="fp16")
            results.append(r)
            acc = [r["final"][t]["acc"] for t in ORDER]
            print(f"\n=== budget={budget} bucket_m={m} bytes={r['memory_bytes']} ===")
            print("  acc", [round(x, 3) for x in acc], "avg", round(sum(acc)/3, 4),
                  "drop", [round(r['forgetting'][t]['acc_drop'], 3) for t in ORDER], flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"epochs": a.epochs, "lr": a.lr,
                                                           "seed": 42, "order": ORDER,
                                                           "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
