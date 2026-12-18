"""Frozen multi-task dataset integrity checks (no scoring/tuning)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.lcqmc_train import read as lcqmc_read  # noqa: E402
from tools.chid_eval import examples as chid_examples  # noqa: E402
from tools.cmrc_eval import load_qas as cmrc_load  # noqa: E402


def test_frozen_sizes():
    assert len(lcqmc_read(ROOT / "data/eval/lcqmc/test.txt", 100)) == 100
    wsc = [json.loads(l) for l in
           (ROOT / "data/eval/clue/wsc/dev.json").open(encoding="utf-8") if l.strip()]
    assert len(wsc[:100]) == 100
    assert all(r.get("label") in ("true", "false") for r in wsc[:100])
    assert len(chid_examples(100)) == 100
    assert len(cmrc_load(100)) == 100
    ocnli = [json.loads(l) for l in
             (ROOT / "data/eval/ocnli_dev.json").open(encoding="utf-8") if l.strip()]
    assert len(ocnli[:100]) == 100
    print("       frozen task sets: OCNLI/LCQMC/WSC/CHID/CMRC each 100")


if __name__ == "__main__":
    test_frozen_sizes()
    print("\n1/1 passed")
