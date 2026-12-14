"""Generate a Markdown evening report from read-only state."""
from __future__ import annotations

import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.p2_health import STATUS, check  # noqa: E402
from tools.project_audit import MEMORY, audit  # noqa: E402
from tools.project_stats import compute  # noqa: E402
from tools.soak_summary import summarize  # noqa: E402

SOAK = ROOT / "data/state/soak_watch.jsonl"


def build_report() -> str:
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    memory = json.loads(MEMORY.read_text(encoding="utf-8"))
    health = check(time.time() - STATUS.stat().st_mtime, 90.0)
    health.update({
        "build": status.get("build"),
        "project": (status.get("project") or {}).get("text", ""),
        "gate": (status.get("project_gate") or {}).get("reason", ""),
        "blocked": status.get("goal_next_blocked", ""),
        "active": status.get("active_goal_text", ""),
        "source": status.get("active_goal_source", ""),
        "goal_total": status.get("goal_total"),
        "goal_idle_s": status.get("goal_idle_s"),
    })
    projects = compute(list(memory.get("project_history", [])))
    soak_rows = [json.loads(line) for line in SOAK.read_text(
        encoding="utf-8").splitlines() if line.strip()] if SOAK.exists() else []
    soak = summarize(soak_rows)
    check_result = audit(status, memory)
    lines = [
        "# 小灯项目系统 · 晚间运行报告",
        "",
        f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- build：{health.get('build')}",
        f"- P2 健康：{'ok' if health['ok'] else 'FAIL'}（状态年龄 {health['age_s']}s）",
        f"- active：{health.get('active')!r}（source={health.get('source') or '无'}）",
        f"- project：{health.get('project') or '空'}",
        f"- 项目门禁：{health.get('gate') or '无'}",
        f"- 目标阻塞：{health.get('blocked') or '无'}",
        "",
        "## 项目历史",
        "",
        f"- 总数 {projects['total']} / 完成 {projects['completed']} / 放弃 {projects['abandoned']}",
        f"- 完成率 {projects['completion_rate']:.1%}",
        f"- 不同主题 {projects['distinct_themes']}",
        f"- 旧自述污染主题 {projects['meta_theme_count']}",
        f"- 阶段数 {projects['stages_total']}，阶段成功率 {projects['stage_success_rate']:.1%}",
        f"- 来源分布 {projects['source_counts']}",
        "",
        "## Soak",
        "",
        f"- ticks {soak['ticks']}",
        f"- 真实 health 失败 {soak['health_failures_real']}",
        f"- 未知维护失败 {soak['health_failures_unknown']}",
        f"- 维护 tick {soak['maintenance_ticks']}",
        f"- audit 失败 {soak['audit_failures']}",
        f"- 项目出现 tick {soak['project_ticks']}",
        f"- 来源 {soak['sources']}",
        f"- 最大目标空闲 {soak['max_goal_idle_s']}s",
        "",
        "## 一致性",
        "",
        f"- audit ok：{check_result['ok']}",
        f"- errors：{check_result['errors']}",
        f"- warnings：{check_result['warnings']}",
        "",
        "## 边界",
        "",
        "- 项目主题只接受 input/concern/self 来源；memory/recall 不建项目。",
        "- 没有干净主题或合法来源时允许项目为空，不硬凑。",
        "- 主观体验/意识未证明。",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    sys.stdout.write(build_report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
