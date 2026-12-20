"""Isolated tests for living-memory capacity policies (no live P2/terrain edits)."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import json
from collections import deque

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.L5_cognition.terrain import Attractor, StateSpace  # noqa: E402
from src.L5_cognition.memory_research import (  # noqa: E402
    compact_region_record, complete_region_record, fold_to_capacity_curve,
    enforce_members_protected_floor, enforce_members_protected_tier, enforce_members_recency,
    fold_to_capacity_tiered, fold_to_capacity_tiered_quota, fold_to_capacity_tiered_score,
    forgetting_scores, retention_summary, select_diverse_members,
)
from src.common.external_memory import ExternalMemory  # noqa: E402


def _space(now=1000, n=20):
    ss = StateSpace(dim=8)
    ss._total_steps = now
    tmp = tempfile.TemporaryDirectory()
    ss.external_memory = ExternalMemory(pathlib.Path(tmp.name) / "folded.jsonl")
    ss._tmp_keep = tmp  # keep the temp dir alive for the test
    before = []
    for i in range(n):
        a = Attractor(mu=np.full(8, 0.1 * i), amp=0.5)
        a.uid = i + 1
        a._assigned = 6
        a._born_step = 0
        if i < 5:
            # "刻骨铭心" but old: peak surprise high, last visit long ago
            a._last_seen_step = 100
            a._peak_surprise = 10.0
            dt = now - 100
        else:
            a._last_seen_step = now - (100 + 25 * (i - 5))
            a._peak_surprise = 0.1
            dt = now - a._last_seen_step
        ss._attractors.append(a)
        before.append({"uid": a.uid, "_peak_surprise": a._peak_surprise, "dt": dt, "assigned": a._assigned})
    return ss, before


def test_curve_score_protects_old_high_surprise():
    ss, before = _space()
    scores = forgetting_scores(ss)
    # high-surprise old regions must have lower forget-readiness than ordinary
    assert max(scores[:5]) < min(scores[5:]), (max(scores[:5]), min(scores[5:]))
    print("       curve score: high-surprise old regions have lower forget-readiness")


def test_capacity_curve_keeps_high_surprise_where_recency_folds_them():
    before = [{"uid": i + 1, "_peak_surprise": 10.0 if i < 5 else 0.1,
               "dt": 900 if i < 5 else 100 + 25 * i, "assigned": 6} for i in range(20)]
    # current policy
    cur, _ = _space()
    measure = lambda: 1000 * len(cur.attractors())
    removed_cur = cur.fold_to_capacity(measure, budget_bytes=10_000)
    cur_sum = retention_summary(before, cur)
    # candidate curve policy on a fresh identical space
    cand, _ = _space()
    measure2 = lambda: 1000 * len(cand.attractors())
    removed_cand = fold_to_capacity_curve(cand, measure2, budget_bytes=10_000)
    cand_sum = retention_summary(before, cand)
    assert len(cur.attractors()) <= 10 and len(cand.attractors()) <= 10
    assert len(cur.attractors()) >= 1 and len(cand.attractors()) >= 1
    assert cand_sum["high_retention"] > cur_sum["high_retention"], (cur_sum, cand_sum)
    assert cur_sum["high_retention"] == 0.0 and cand_sum["high_retention"] == 1.0, (cur_sum, cand_sum)
    assert removed_cur == 10 and removed_cand == 10
    assert len(list(cur.external_memory.read())) == removed_cur
    assert len(list(cand.external_memory.read())) == removed_cand
    print("       recency folds high-surprise old regions first; curve keeps all 5",
          cur_sum["high_retention"], "->", cand_sum["high_retention"])


def test_curve_policy_leaves_one_region_on_absurd_budget():
    ss, _ = _space()
    removed = fold_to_capacity_curve(ss, lambda: 1000 * len(ss.attractors()), budget_bytes=0)
    assert len(ss.attractors()) == 1 and removed == 19
    print("       curve policy also never empties the body")


def test_forgetting_scores_len_and_finite():
    ss, _ = _space()
    s = forgetting_scores(ss)
    assert len(s) == 20 and all(np.isfinite(x) and x >= 0 for x in s)
    print("       forgetting scores finite and aligned to regions")


def test_complete_region_record_keeps_peak_and_members_roundtrip():
    a = Attractor(mu=np.arange(8, dtype=float), amp=0.5, scale=2.0)
    a.uid = 17
    a._assigned = 9
    a._peak_surprise = 0.125
    a.members = deque([np.ones(8), np.full(8, 2.0)], maxlen=64)
    rec = complete_region_record(a)
    rt = json.loads(json.dumps(rec))
    assert rt["uid"] == 17 and rt["_peak_surprise"] == 0.125
    assert rt["member_count"] == 2 and len(rt["members"]) == 2
    assert rt["members"][0] == [1.0] * 8 and rt["mu"] == list(map(float, range(8)))
    assert rt["members"] != [None, None]
    print("       complete record keeps peak + deque members through JSON")


def test_compact_region_record_caps_members_and_keeps_peak():
    a = Attractor(mu=np.arange(8, dtype=float), amp=0.5, scale=2.0)
    a.uid = 18
    a._peak_surprise = 0.25
    members = [np.zeros(8), np.ones(8), np.full(8, 2.0), np.full(8, 3.0), np.full(8, 4.0)]
    a.members = deque(members, maxlen=64)
    rec = compact_region_record(a, max_members=2)
    assert rec["_peak_surprise"] == 0.25 and rec["uid"] == 18
    assert rec["member_count"] == 2 and len(rec["members"]) == 2
    assert rec["member_sampling"] == "diverse_top2"
    assert json.loads(json.dumps(rec))["member_count"] == 2
    # deterministic selection, and max_members>=all returns all
    assert select_diverse_members(members, 2) == rec["members"]
    assert len(select_diverse_members(rec["members"], 10)) == 2
    print("       compact record: peak kept, members capped to 2 diverse")


def test_tiered_protection_keeps_top_surprise_tier_at_extreme_budget():
    before = [{"uid": i + 1, "_peak_surprise": 10.0 if i < 5 else 0.1,
               "dt": 900 if i < 5 else 100 + 25 * i, "assigned": 6} for i in range(20)]
    ss, _ = _space()
    removed = fold_to_capacity_tiered(ss, lambda: 1000 * len(ss.attractors()),
                                      budget_bytes=5_000, protected_fraction=0.25)
    summary = retention_summary(before, ss)
    assert len(ss.attractors()) <= 5 and len(ss.attractors()) >= 1
    assert summary["high_retention"] == 1.0, summary
    assert removed == 20 - len(ss.attractors())
    print("       tiered 25% protection keeps all 5/5 high-surprise at 25% budget")


def test_member_cleanup_protects_high_surprise_members():
    ss, _ = _space()
    for i, a in enumerate(ss.attractors()):
        a.members = deque([[float(j)] for j in range(4)], maxlen=64)
        a._last_seen_step = 100 if i < 5 else 900 + i  # high-surprise old regions
    before = {a.uid: len(a.members) for a in ss.attractors()}
    # make copies for both policies
    ss2, _ = _space()
    for i, a in enumerate(ss2.attractors()):
        a.members = deque([[float(j)] for j in range(4)], maxlen=64)
        a._last_seen_step = 100 if i < 5 else 900 + i
    enforce_members_recency(ss, 20)                 # 5 regions * 4 kept -> oldest 15 emptied
    enforce_members_protected_tier(ss2, 20, 0.25, 2)
    high1 = sum(len(a.members) > 0 for a in ss.attractors()[:5])
    high2 = sum(len(a.members) > 0 for a in ss2.attractors()[:5])
    assert high2 == 5 and high2 >= high1, (high1, high2)
    assert sum(len(a.members) for a in ss2.attractors()) <= 20
    print("       member cleanup protects high-surprise old regions:", high1, "->", high2)


def test_member_floor_keeps_two_for_high_and_spares_ordinary():
    def make():
        ss, _ = _space()
        for i, a in enumerate(ss.attractors()):
            a.members = deque([[float(j)] for j in range(4)], maxlen=64)
            a._last_seen_step = 100 if i < 5 else 900 + i
            a._peak_surprise = 10.0 if i < 5 else 0.1
        return ss
    a = make(); b = make()
    enforce_members_protected_tier(a, 20, 0.25, 2)
    enforce_members_protected_floor(b, 20, 0.25, 2)
    high_a = sum(len(x.members) for x in a.attractors()[:5])
    high_b = sum(len(x.members) for x in b.attractors()[:5])
    ordinary_a = sum(len(x.members) > 0 for x in a.attractors()[5:])
    ordinary_b = sum(len(x.members) > 0 for x in b.attractors()[5:])
    assert high_a == 20 and high_b == 10  # all-keep vs floor-2 per high region
    assert ordinary_b > ordinary_a and ordinary_b >= 1
    assert sum(len(x.members) for x in b.attractors()) <= 20
    print("       floor2: high keeps 2 each; ordinary with members", ordinary_a, "->", ordinary_b)
    c = make()
    enforce_members_protected_floor(c, 30, 0.25, 2)   # floor2 candidate with more budget
    d = make()
    enforce_members_protected_floor(d, 30, 0.25, 4)   # floor4 keeps up to 4 per high region
    assert sum(len(x.members) for x in d.attractors()[:5]) == 20
    assert sum(len(x.members) for x in d.attractors()) <= 30
    print("       floor4: high keeps 4 each within budget")


def test_tiered_score_protects_by_cumulative_importance():
    before = [{"uid": i + 1, "_peak_surprise": 9.0 if i < 5 else 0.1,
               "dt": 900 if i < 5 else 100 + 25 * i, "assigned": 100 if i < 5 else 1}
              for i in range(20)]
    ss, _ = _space()
    fold_to_capacity_tiered_score(ss, lambda: 1000 * len(ss.attractors()),
                                  budget_bytes=5_000, protected_fraction=0.25,
                                  score_fn=lambda a: a._peak_surprise * max(1, a._assigned))
    summary = retention_summary(before, ss)
    assert summary["high_retention"] == 1.0, summary
    assert 1 <= len(ss.attractors()) <= 5
    print("       score-tiered protection keeps 5/5 high-by-assigned at 25% budget")


def test_tiered_quota_hybrid_seats_history_and_current():
    ss, _ = _space()
    for i, a in enumerate(ss.attractors()):
        if i < 5:
            a._peak_surprise = 9.0; a._assigned = 100          # historical highs
        elif i >= 15:
            a._peak_surprise = 12.0; a._assigned = 1            # current highs
        else:
            a._peak_surprise = 0.1; a._assigned = 1
    fold_to_capacity_tiered_quota(
        ss, lambda: 1000 * len(ss.attractors()), budget_bytes=5_000,
        protected_fraction=0.25,
        quotas=[(0.5, lambda a: a._peak_surprise * max(1, a._assigned)),
                (0.5, lambda a: a._peak_surprise)])
    kept = [a for a in ss.attractors()]
    old_kept = sum(1 for a in kept if a._assigned == 100)
    new_kept = sum(1 for a in kept if a._peak_surprise == 12.0)
    assert old_kept >= 2 and new_kept >= 3 and len(kept) == 5, (old_kept, new_kept, len(kept))
    print("       hybrid quota seats: old historical", old_kept, "+ new current", new_kept)


if __name__ == "__main__":
    for fn in (test_curve_score_protects_old_high_surprise,
               test_capacity_curve_keeps_high_surprise_where_recency_folds_them,
               test_curve_policy_leaves_one_region_on_absurd_budget,
               test_forgetting_scores_len_and_finite,
               test_complete_region_record_keeps_peak_and_members_roundtrip,
               test_compact_region_record_caps_members_and_keeps_peak,
               test_tiered_protection_keeps_top_surprise_tier_at_extreme_budget,
               test_member_cleanup_protects_high_surprise_members,
               test_member_floor_keeps_two_for_high_and_spares_ordinary,
               test_tiered_score_protects_by_cumulative_importance,
               test_tiered_quota_hybrid_seats_history_and_current):
        fn()
    print("\n11/11 passed")
