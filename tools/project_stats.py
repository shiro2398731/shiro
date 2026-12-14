"""Read-only project history statistics.

Usage:
    python tools/project_stats.py [--json]
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEMORY = ROOT / "data/state/dialogue_memory.json"


def compute(history: list[dict]) -> dict:
    total = len(history)
    completed = sum(1 for r in history if r.get("status") == "completed")
    abandoned = sum(1 for r in history if r.get("status") == "abandoned")
    themes = collections.Counter(
        str(r.get("text", "") or "") for r in history)
    meta = [t for t in themes
            if t.startswith(("我在把", "我正在", "我把", "我刚", "我放弃"))]
    stages = [s for r in history for s in (r.get("stages") or [])]
    stage_success = sum(1 for s in stages if s.get("success"))
    latest = stages[-1] if stages else {}
    sources = collections.Counter(
        str(r.get("source", "unknown")) for r in history)
    return {
        "total": total,
        "completed": completed,
        "abandoned": abandoned,
        "completion_rate": round(completed / total, 3) if total else 0.0,
        "distinct_themes": len(themes),
        "top_themes": themes.most_common(5),
        "meta_theme_count": len(meta),
        "meta_themes": sorted(meta),
        "avg_goals": round(
            sum(int(r.get("goals", 0)) for r in history) / total, 2)
        if total else 0.0,
        "stages_total": len(stages),
        "stages_success": stage_success,
        "stage_success_rate": round(stage_success / len(stages), 3)
        if stages else 0.0,
        "avg_stages": round(len(stages) / total, 2) if total else 0.0,
        "latest_stage": latest,
        "source_counts": dict(sources),
    }


def main() -> int:
    data = json.loads(MEMORY.read_text(encoding="utf-8"))
    stats = compute(list(data.get("project_history", [])))
    if "--json" in sys.argv:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print(f"total={stats['total']} completed={stats['completed']} "
              f"abandoned={stats['abandoned']} "
              f"rate={stats['completion_rate']:.1%}")
        print(f"distinct_themes={stats['distinct_themes']} "
              f"meta_themes={stats['meta_theme_count']} "
              f"avg_goals={stats['avg_goals']}")
        print(f"stages={stats['stages_total']} "
              f"stage_success_rate={stats['stage_success_rate']:.1%} "
              f"latest_stage={stats['latest_stage'].get('text', '')}")
        print(f"sources={stats['source_counts']}")
        for text, n in stats["top_themes"]:
            print(f"  {n}x {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
