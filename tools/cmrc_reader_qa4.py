"""CMRC2018 internal span reader: 330M hidden states -> train-only start/end heads."""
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
from transformers import AutoModel, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.cmrc_eval import grams, norm, f1  # noqa: E402
CMRC = ROOT / "data/eval/clue/cmrc2018"
NAME = "uer/roberta-base-chinese-extractive-qa"
TRAIN_LIMIT = 9000
MODEL_FILE = ROOT / "data/eval/cmrc_reader.npz"


def load(split):
    data = json.load((CMRC / f"{split}.json").open(encoding="utf-8"))
    out = []
    for article in data["data"]:
        for para in article["paragraphs"]:
            for qa in para["qas"]:
                out.append((para["context"], qa["question"], qa["answers"][0]["text"]))
    return out


def best_sentence(context, question):
    sents = [s for s in re.split(r"(?<=[。！？!?；;])", context) if s.strip()]
    if not sents:
        return "", ""
    qg = grams(question)
    s = max(sents, key=lambda z: len(grams(z) & qg) / max(1, len(qg)))
    return s, s


def encode(examples, tok, model):
    feats, starts, ends = [], [], []
    # question+context manual token ids and offsets
    for context, q, gold in examples:
        sent = max([s for s in re.split(r"(?<=[。！？!?；;])", context) if s.strip()],
                   key=lambda z: len(grams(z) & grams(q)) / max(1, len(grams(q))))
        qids = tok(q, add_special_tokens=False)["input_ids"]
        sent_enc = tok(sent, add_special_tokens=False, return_offsets_mapping=True,
                       truncation=True, max_length=96)
        sids = sent_enc["input_ids"]
        if not sids:
            continue
        ids = [tok.cls_token_id] + qids + [tok.sep_token_id] + sids + [tok.sep_token_id]
        offs = sent_enc["offset_mapping"]
        maxlen = getattr(tok, "model_max_length", 512)
        if maxlen > 512:
            maxlen = 512
        ids = ids[:maxlen]
        start_ctx = len(qids) + 2
        sent_positions = list(range(start_ctx, min(start_ctx + len(sids), len(ids))))
        if not sent_positions:
            continue
        mask = [1] * len(ids)
        inp = torch.tensor([ids])
        with torch.no_grad():
            h = model(input_ids=inp, attention_mask=torch.tensor([mask])).last_hidden_state[0]
        hq = h[1:1 + len(qids)].mean(0) if qids else h[0]
        for p in sent_positions:
            feats.append(torch.cat([h[p], hq]).numpy())
        # locate answer in sentence
        ans = gold.strip()
        pos = sent.find(ans) if ans else -1
        if pos < 0:
            pos = sent.find(ans.replace(" ", "")) if ans else -1
        starts.append(sent_positions[0] + 1)  # placeholder
        ends.append(sent_positions[0])
        if pos >= 0:
            a, b = pos, pos + len(ans)
            ov = [k for k, (x, y) in enumerate(offs) if y > a and x < b]
            if ov:
                starts[-1] = sent_positions[ov[0]]
                ends[-1] = sent_positions[ov[-1]]
    return np.asarray(feats, dtype=np.float32), starts, ends


def main():
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(NAME)
    model = AutoModel.from_pretrained(NAME).eval()
    train = [x for x in load("train") if norm(x[2]) in norm(x[0])][:TRAIN_LIMIT]
    print("train examples", len(train), flush=True)
    # build per-example features sequentially to avoid holding huge lists
    Xs, ys, ye = [], [], []
    rows = []
    for idx, (context, q, gold) in enumerate(train):
        sent = max([s for s in re.split(r"(?<=[。！？!?；;])", context) if s.strip()],
                   key=lambda z: len(grams(z) & grams(q)) / max(1, len(grams(q))))
        qids = tok(q, add_special_tokens=False)["input_ids"]
        se = tok(sent, add_special_tokens=False, return_offsets_mapping=True,
                 truncation=True, max_length=96)
        sids = se["input_ids"]
        if not sids:
            continue
        ids = ([tok.cls_token_id] + qids + [tok.sep_token_id] + sids +
               [tok.sep_token_id])[:256]
        start_ctx = len(qids) + 2
        sent_positions = list(range(start_ctx, min(start_ctx + len(sids), len(ids))))
        if not sent_positions:
            continue
        with torch.no_grad():
            h = model(input_ids=torch.tensor([ids]),
                      attention_mask=torch.ones(1, len(ids), dtype=torch.long)).last_hidden_state[0]
        hq = h[1:1 + len(qids)].mean(0)
        for p in sent_positions:
            Xs.append(np.concatenate([torch.cat([h[p], hq]).numpy(), np.array([(p - sent_positions[0]) / 20.0, len(ids) / 100.0], dtype=np.float32)]))
        ans = gold.strip()
        pos = sent.find(ans)
        ystart = np.zeros(len(ids), dtype=np.int8)
        yend = np.zeros(len(ids), dtype=np.int8)
        if pos >= 0:
            ov = [k for k, (x, y) in enumerate(se["offset_mapping"])
                  if y > pos and x < pos + len(ans)]
            if ov:
                ystart[sent_positions[0] + ov[0]] = 1
                yend[sent_positions[0] + ov[-1]] = 1
        ys.append(ystart[sent_positions])
        ye.append(yend[sent_positions])
        if idx % 100 == 0:
            print("extract", idx, "/", len(train), flush=True)
    X = np.asarray(Xs, dtype=np.float32)
    ystart = np.concatenate(ys)
    yend = np.concatenate(ye)
    print("X", X.shape, "start", ystart.sum(), "end", yend.sum(), flush=True)
    cs = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=0.3))
    ce = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=0.3))
    cs.fit(X, ystart)
    ce.fit(X, yend)
    dev = load("dev")[:100]
    em = fl = 0.0
    for context, q, gold in dev:
        sent = max([s for s in re.split(r"(?<=[。！？!?；;])", context) if s.strip()],
                   key=lambda z: len(grams(z) & grams(q)) / max(1, len(grams(q))))
        qids = tok(q, add_special_tokens=False)["input_ids"]
        se = tok(sent, add_special_tokens=False, return_offsets_mapping=True,
                 truncation=True, max_length=96)
        sids = se["input_ids"]
        ids = ([tok.cls_token_id] + qids + [tok.sep_token_id] + sids +
               [tok.sep_token_id])[:256]
        start_ctx = len(qids) + 2
        sent_positions = list(range(start_ctx, min(start_ctx + len(sids), len(ids))))
        with torch.no_grad():
            h = model(input_ids=torch.tensor([ids]),
                      attention_mask=torch.ones(1, len(ids), dtype=torch.long)).last_hidden_state[0]
        hq = h[1:1 + len(qids)].mean(0)
        F = np.asarray([np.concatenate([torch.cat([h[p], hq]).numpy(), np.array([(p - sent_positions[0]) / 20.0, len(ids) / 100.0], dtype=np.float32)]) for p in sent_positions])
        ps = cs.predict_proba(F)[:, 1]
        pe = ce.predict_proba(F)[:, 1]
        best = None
        for i in range(len(ps)):
            for j in range(i, min(len(ps), i + 16)):
                sc = ps[i] + pe[j]
                if best is None or sc > best[0]:
                    best = (sc, i, j)
        if best is None:
            pred = ""
        else:
            i, j = best[1], best[2]
            a = se["offset_mapping"][i][0]
            b = se["offset_mapping"][j][1]
            pred = sent[a:b]
        em += norm(pred) == norm(gold)
        fl += f1(pred, gold)
    print(f"CMRC frozen100 reader: EM={em:.1f}/100={em:.1f}% F1={fl:.1f}%")


if __name__ == "__main__":
    main()




