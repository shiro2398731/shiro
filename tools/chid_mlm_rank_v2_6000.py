"""CHID internal ranker: v2 language module + corrected target-only masks."""
from __future__ import annotations

import json
import collections
import pathlib
import re
import sys

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from transformers import AutoModelForMaskedLM, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.language_modules import load as load_module  # noqa: E402
from tools.chid_train import feats  # noqa: E402

CHID = ROOT / "data/eval/clue/chid"
NAME = "mmdjiji/bert-chinese-idioms"
PLACE = re.compile(r"#idiom\d+#")


def examples(split, limit):
    rows = [json.loads(l) for l in (CHID / f"{split}.json").open(encoding="utf-8") if l.strip()]
    ans = json.load((CHID / f"{split}_answer.json").open(encoding="utf-8"))
    out = []
    for r in rows:
        for content in r["content"]:
            for m in PLACE.finditer(content):
                key = m.group(0)
                if key not in ans:
                    continue
                a = max(0, m.start() - 100)
                raw = content[a:m.end() + 100]
                before = m.start() - a
                ctx = raw[:before] + "[TARGET]" + raw[before + len(key):]
                ctx = PLACE.sub("□", ctx)
                out.append((ctx, r["candidates"], ans[key]))
                if len(out) >= limit:
                    return out
    return out


def mlm_scores(model, tok, ctx, cands):
    text = ctx.replace("[TARGET]", "[MASK][MASK][MASK][MASK]")
    b = tok(text, return_tensors="pt", truncation=True, max_length=256)
    with torch.no_grad():
        logits = model(**b).logits[0]
    mpos = [i for i, x in enumerate(b["input_ids"][0].tolist()) if x == tok.mask_token_id][:4]
    out = []
    for c in cands:
        cids = tok(c, add_special_tokens=False)["input_ids"][:len(mpos)]
        sc = sum(float(torch.log_softmax(logits[mpos[k]], -1)[tid]) for k, tid in enumerate(cids))
        out.append(sc / max(1, len(cids)))
    return out


def main():
    torch.set_num_threads(4)
    mod = load_module("chid_idiom_v2")
    assert mod["ok"], mod
    model = AutoModelForMaskedLM.from_pretrained(NAME, local_files_only=True)
    sd = torch.load(pathlib.Path(mod["path"]) / "model_fp16.pt", map_location="cpu")
    sd = {k: (torch.nan_to_num(v.float(), nan=0.0, posinf=0.0, neginf=0.0)
              if torch.is_tensor(v) and torch.is_floating_point(v) else v)
          for k, v in sd.items()}
    model.load_state_dict(sd, strict=False)
    model.float().eval()
    tok = AutoTokenizer.from_pretrained(mod["path"], local_files_only=True)
    defs = json.load((CHID / "idiomDict.json").open(encoding="utf-8"))
    tr, te = examples("train", 6000), examples("dev", 100)
    counts = collections.Counter()
    for _, cands, gold in tr:
        counts[cands[gold]] += 1

    def build(exs):
        rows, ys = [], []
        for ctx, cands, gold in exs:
            ms = mlm_scores(model, tok, ctx, cands)
            for i, c in enumerate(cands):
                rows.append([ms[i]] + feats(ctx, c, defs, counts))
                ys.append(1 if i == gold else 0)
        return np.asarray(rows, dtype=np.float64), np.asarray(ys)

    Xtr, ytr = build(tr)
    Xte, _ = build(te)
    print("nan", np.isnan(Xtr).sum(), np.isnan(Xte).sum(), flush=True)
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    clf.fit(Xtr, ytr)
    ok = 0
    for j, (_, cands, gold) in enumerate(te):
        sc = clf.decision_function(Xte[j * 10:(j + 1) * 10])
        ok += int(int(np.argmax(sc)) == gold)
    print(f"CHID v2 internal ranker: frozen100 {ok}/100 = {ok/100:.1%}")


if __name__ == "__main__":
    main()


