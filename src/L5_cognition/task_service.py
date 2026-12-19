"""Unified internal task service: load verified task heads and predict.

Only self-contained internal heads are runnable without a language encoder.
Encoder-dependent heads (OCNLI/CMRC) return an explicit refusal; this service
never calls an external task head or a generative LLM for judgment.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.L5_cognition import task_modules as tm  # noqa: E402
from src.L5_cognition.capability_catalog import get as catalog_get, counts  # noqa: E402

SELF_CONTAINED = {
    "lcqmc": "lcqmc_internal_v1",
    "chnsenticorp": "chnsenticorp_internal_v1",
    "weibo_senti": "weibo_senti_internal_v1",
    "thucnews": "thucnews_internal_v1",
}
DEPENDENT = {"ocnli", "cmrc"}


def health() -> dict:
    mods = {}
    for task, modid in SELF_CONTAINED.items():
        r = tm.load(modid)
        mods[task] = {"module": modid, "ok": r.get("ok", False),
                      "version": r.get("version")}
    cap = tm.capacity()
    return {"ok": all(m["ok"] for m in mods.values()) and cap["remaining_bytes"] >= 0,
            "tasks": mods, "capacity": cap, "catalog": counts()}


def predict(task_id: str, text: str, text2: str | None = None) -> dict:
    t = catalog_get(task_id)
    if t is None:
        return {"ok": False, "reason": "unknown_task"}
    if task_id in DEPENDENT:
        return {"ok": False, "reason": "encoder_dependent",
                "detail": "该内部头仍以外部编码器隐藏态为输入；不在本服务偷用编码器/外部任务头"}
    modid = SELF_CONTAINED.get(task_id)
    if not modid:
        return {"ok": False, "reason": "head_not_persisted"}
    mod = tm.load(modid)
    if not mod.get("ok"):
        return {"ok": False, "reason": "module_missing_or_checksum", "module": modid}
    d = pathlib.Path(mod["path"])
    if task_id == "lcqmc":
        if text2 is None:
            return {"ok": False, "reason": "need_text2"}
        from tools.lcqmc_train import features
        z = np.load(d / "lcqmc_hash_logreg_v1.npz")
        ids = features(text, text2)
        zlogit = float(z["W"][ids].sum() + z["b"])
        label = 1 if zlogit > 0 else 0
        return {"ok": True, "task": task_id, "label": label,
                "confidence": round(abs(1 / (1 + np.exp(-zlogit)) - 0.5) * 2, 3)}
    import joblib
    fn = d / f"{modid}_tfidf_v1.joblib"
    clf = joblib.load(fn)
    label = clf.predict([text])[0]
    return {"ok": True, "task": task_id, "label": str(label)}


def main() -> int:
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--health", action="store_true")
    ap.add_argument("--predict")
    ap.add_argument("--text", default="")
    ap.add_argument("--text2", default=None)
    a = ap.parse_args()
    if a.predict:
        print(json.dumps(predict(a.predict, a.text, a.text2), ensure_ascii=False, indent=2))
        return 0
    if a.health:
        h = health()
        print(json.dumps(h, ensure_ascii=False, indent=2))
        return 0 if h["ok"] else 1
    from src.L5_cognition.capability_catalog import list_tasks
    for t in list_tasks():
        print(f"{t['id']:14s} {t['family']:24s} {t['metric']:28s} {t['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
