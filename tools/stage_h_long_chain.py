"""Stage H round 9: four-task sequential chain including weibo_senti."""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.learning_space import run_sequential, run_shared_base_adapters  # noqa: E402
from tools.continual_bench import afqmc, lcqmc  # noqa: E402

N_TRAIN, N_DEV = 3000, 776
ORDER = ["LCQMC", "AFQMC", "ChnSentiCorp", "weibo_senti"]


def senti_rows(path, encoding):
    rows = []
    with path.open(encoding=encoding, errors="ignore") as fh:
        for r in csv.DictReader(fh):
            rows.append((r["review"], int(r["label"])))
    random.Random(42).shuffle(rows)
    n = len(rows)
    dev = [(x, "", y) for x, y in rows[n // 10:2 * (n // 10)][:N_DEV]]
    train = [(x, "", y) for x, y in rows[2 * (n // 10):2 * (n // 10) + N_TRAIN]]
    return {"train": train, "dev": dev}


def make_tasks():
    return {
        "LCQMC": {"train": lcqmc("train", N_TRAIN), "dev": lcqmc("dev", N_DEV)},
        "AFQMC": {"train": afqmc("train", N_TRAIN), "dev": afqmc("dev", N_DEV)},
        "ChnSentiCorp": senti_rows(ROOT / "data/eval/sentiment/chnsenticorp.csv", "utf-8"),
        "weibo_senti": senti_rows(ROOT / "data/eval/sentiment/weibo_senti.csv", "utf-8-sig"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", default="12288,49152")
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=0.08)
    ap.add_argument("--out", default=str(ROOT / "data/experiments/stage_h_long_chain_results.json"))
    a = ap.parse_args()
    tasks = make_tasks()
    results = []
    for budget in [int(x) for x in a.budgets.split(",")]:
        for mode in ("shared", "dedicated"):
            r = run_sequential(tasks, ORDER, budget, mode=mode, epochs=a.epochs, lr=a.lr, seed=42)
            r["experiment"] = mode
            results.append(r)
        r = run_shared_base_adapters(tasks, ORDER, budget, adapter_k=a.k, epochs=a.epochs,
                                     lr=a.lr, seed=42, adapter_quant="fp16")
        r["experiment"] = "adapters_fp16"
        results.append(r)
        print(f"\n=== long chain budget={budget} ===")
        for r in results[-3:]:
            acc = [r["final"][t]["acc"] for t in ORDER]
            bal = [r["final"][t]["bal_acc"] for t in ORDER]
            drop = [r["forgetting"][t]["acc_drop"] for t in ORDER]
            print(f"  {r['experiment']:13s} bytes={r['memory_bytes']} "
                  f"avgacc={sum(acc)/4:.4f} avgbal={sum(bal)/4:.4f} "
                  f"acc={[round(x,3) for x in acc]} maxdrop={max(drop):.3f} "
                  f"drop={[round(x,3) for x in drop]}", flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps({"config": {"order": ORDER, "epochs": a.epochs,
                                                           "lr": a.lr, "k": a.k,
                                                           "n_train": N_TRAIN, "n_dev": N_DEV},
                                                 "results": results}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
    print("saved", a.out)


if __name__ == "__main__":
    main()
