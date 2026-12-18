"""CHID: internal ranker on MLM language scores + lexical features (train only)."""
from __future__ import annotations

import json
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
from tools.chid_train import feats, examples  # noqa: E402

CHID = ROOT / "data/eval/clue/chid"
NAME = "mmdjiji/bert-chinese-idioms"
PLACE = re.compile(r"#idiom\d+#")


def mlm_scores(model, tok, ctx, cands):
    text = PLACE.sub("[MASK][MASK][MASK][MASK]", ctx)
    b = tok(text, return_tensors="pt", truncation=True, max_length=512)
    with torch.no_grad():
        logits = model(**b).logits[0]
    ids = b["input_ids"][0].tolist()
    mpos = [i for i, x in enumerate(ids) if x == tok.mask_token_id][:4]
    out = []
    for c in cands:
        cids = tok(c, add_special_tokens=False)["input_ids"]
        sc = 0.0
        for k, tid in enumerate(cids[:len(mpos)]):
            sc += float(torch.log_softmax(logits[mpos[k]], dim=-1)[tid])
        out.append(sc / max(1, len(cids)))
    return out


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModelForMaskedLM.from_pretrained(NAME)
    sd = torch.load(ROOT / 'data/eval/chid_mlm_ft/model_fp16.pt', map_location='cpu')
    sd = {k: (torch.nan_to_num(v.float(), nan=0.0, posinf=0.0, neginf=0.0) if torch.is_tensor(v) and torch.is_floating_point(v) else v) for k, v in sd.items()}
    model.load_state_dict(sd, strict=False)
    model.float().eval()
    defs = json.load((CHID / "idiomDict.json").open(encoding="utf-8"))
    tr = examples("train", 1000)
    te = examples("dev", 100)

    def build(exs):
        rows, y = [], []
        for ctx, cands, gold in exs:
            ms = mlm_scores(model, tok, ctx, cands)
            for i, c in enumerate(cands):
                rows.append([ms[i]] + feats(ctx, c, defs, {}))
                y.append(1 if i == gold else 0)
        return np.asarray(rows, dtype=np.float64), np.asarray(y)

    # frequency counts learned on train
    import collections
    counts = collections.Counter()
    for _, cands, gold in tr:
        counts[cands[gold]] += 1

    def build2(exs):
        rows, y = [], []
        for ctx, cands, gold in exs:
            ms = mlm_scores(model, tok, ctx, cands)
            for i, c in enumerate(cands):
                rows.append([ms[i]] + feats(ctx, c, defs, counts))
                y.append(1 if i == gold else 0)
        return np.asarray(rows, dtype=np.float64), np.asarray(y)

    Xtr, ytr = build2(tr)
    Xte, _ = build2(te)
    print("nan_train", np.isnan(Xtr).sum(), "nan_test", np.isnan(Xte).sum(), flush=True)
    Xtr = np.nan_to_num(Xtr, nan=0.0, posinf=0.0, neginf=0.0)
    Xte = np.nan_to_num(Xte, nan=0.0, posinf=0.0, neginf=0.0)
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    clf.fit(Xtr, ytr)
    ok = 0
    for j, (_, cands, gold) in enumerate(te):
        sc = clf.decision_function(Xte[j * 10:(j + 1) * 10])
        ok += int(int(np.argmax(sc)) == gold)
    print(f"CHID internal MLM+lexical ranker: frozen100 {ok}/100 = {ok/100:.1%}")


if __name__ == "__main__":
    main()

