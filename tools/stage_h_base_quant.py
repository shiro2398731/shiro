"""Stage H round 10: float16 base + float16 sparse adapters."""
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
    ap.add_argument("--ks", default="1024,4096")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--baseline", default=str(ROOT / "data/experiments/stage_h_adapter_results.json"))
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_base_quant_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    base = json.loads(pathlib.Path(a.baseline).read_text(encoding="utf-8"))["results"]
    fp32 = {(r["total_budget_slots"], r["adapter_k"]): r for r in base}
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for k in [int(x) for x in a.ks.split(",")]:
            r = run_shared_base_adapters(tasks, ORDER, budget, adapter_k=k, epochs=a.epochs,
                                         lr=a.lr, seed=42, adapter_quant="fp16", base_quant="fp16")
            results.append(r)
            acc = [r["final"][t]["acc"] for t in ORDER]
            p = fp32.get((budget, k))
            print(f"\n=== budget={budget} k={k} fp16-base+adapter bytes={r['memory_bytes']} "
                  f"(base={r['base_bytes']},adapter={r['adapter_bytes']}) ===")
            print("  acc", [round(x, 3) for x in acc], "avg", round(sum(acc)/3, 4))
            if p is not None:
                pacc = [p["final"][t]["acc"] for t in ORDER]
                print(f"  fp32 bytes={p['memory_bytes']} avg={sum(pacc)/3:.4f} "
                      f"delta_avg={sum(acc)/3 - sum(pacc)/3:+.4f}",
                      "delta_tasks", [round(acc[i]-pacc[i], 3) for i in range(3)], flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"epochs": a.epochs, "lr": a.lr,
                                                           "seed": 42, "order": ORDER,
                                                           "n_train": 3000, "n_dev": 776},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
