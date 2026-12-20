"""Stage H: four-task chain with fp16 base + fp16 adapters."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_shared_base_adapters  # noqa: E402
from tools.stage_h_long_chain import ORDER, make_tasks  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="12288,49152")
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_long_chain_quant_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        r = run_shared_base_adapters(tasks, ORDER, budget, adapter_k=a.k, epochs=a.epochs,
                                     lr=a.lr, seed=42, adapter_quant="fp16", base_quant="fp16")
        r["experiment"] = "adapters_fp16_base_fp16"
        results.append(r)
        acc = [r["final"][t]["acc"] for t in ORDER]
        bal = [r["final"][t]["bal_acc"] for t in ORDER]
        drop = [r["forgetting"][t]["acc_drop"] for t in ORDER]
        print(f"\n=== long chain budget={budget} fp16 base+adapters bytes={r['memory_bytes']} "
              f"(base={r['base_bytes']},adapter={r['adapter_bytes']}) ===")
        print(f"  avgacc={sum(acc)/4:.4f} avgbal={sum(bal)/4:.4f} "
              f"acc={[round(x,3) for x in acc]} maxdrop={max(drop):.3f}", flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"order": ORDER, "epochs": a.epochs,
                                                           "lr": a.lr, "k": a.k,
                                                           "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
