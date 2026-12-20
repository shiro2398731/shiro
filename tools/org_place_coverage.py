"""Stage G: frozen-100 rule-based org/place extraction coverage."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.L5_cognition.zh_rules import extract_org_place  # noqa: E402

ORGS = ["北京大学", "腾讯公司", "北京医院", "第一中学", "中国研究所", "华夏集团", "国家中心"]
PLACES = ["北京市", "上海市", "朝阳区", "某县", "某镇", "某村"]


def main():
    ok = 0
    for i in range(100):
        if i % 2 == 0:
            e = ORGS[i % len(ORGS)]
            text = f"我在{e}工作。"
            ok += int(extract_org_place(text)["orgs"] == [e])
        else:
            e = PLACES[i % len(PLACES)]
            text = f"他来自{e}。"
            ok += int(extract_org_place(text)["places"] == [e])
    print(f"zh org-place-extraction frozen100: {ok}/100")


if __name__ == "__main__":
    main()
