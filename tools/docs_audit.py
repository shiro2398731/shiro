"""Audit current docs and contracts for stale migration wording.

Historical dated records under docs/ are not checked.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CONTRACTS = ROOT / "CONTRACTS"

ROOT_DOCS = [
    "README.md", "ARCHITECTURE.md", "NEXT.md", "HANDOFF.md",
    "PRINCIPLES.md", "BRANCH.md", "ATTACHMENT_目标与当前问题.md",
    "GOAL_RULES.md",
]

DESIGN_DOCS = [
    "2026-12-09_cognitive_cycle.md",
    "2026-12-09_cognitive_route.md",
    "2026-12-09_learned_expression_plan.md",
    "2026-12-10_cognitive_spec_review.md",
    "2026-12-10_concern_tokens.md",
    "2026-12-10_external_counterexamples.md",
    "2026-12-10_implementation_for_review.md",
    "2026-12-10_legacy_shadow_integration.md",
    "2026-12-10_nine_operators_six_layers.md",
    "2026-12-10_six_layer_framework.md",
    "2026-12-11_composition_concurrency.md",
]

CURRENT_DOCS = [
    "README.md",
    "2026-12-15_current_architecture.md",
    "2026-12-10_shiro_alice_full_architecture.md",
    "2026-12-11_live_handoff.md",
    "2026-12-12_status.md",
    "2026-12-12_unproven_items_status.md",
    "2026-12-12_acceptance_evidence.md",
    "2026-12-13_project_diversity_acceptance.md",
    "2026-12-13_p2_stability_acceptance.md",
    "2026-12-14_no_preset_project_design.md",
    "2026-12-14_no_preset_evidence.md",
    "2026-12-14_evening_report.md",
]

BANNED = [
    "旧版", "迁移", "上一版", "修复了", "改成", "原来",
    "本轮修复", "已删除", "曾用", "上一轮",
]


def targets() -> list[pathlib.Path]:
    out = [ROOT / p for p in ROOT_DOCS]
    out += [DOCS / p for p in CURRENT_DOCS + DESIGN_DOCS]
    out += sorted(CONTRACTS.glob("*.md"))
    return out


def audit() -> dict:
    errors: list[str] = []
    checked = 0
    for path in targets():
        if not path.exists():
            errors.append(f"missing: {path.relative_to(ROOT)}")
            continue
        text = path.read_text(encoding="utf-8")
        checked += 1
        if not text.strip():
            errors.append(f"empty: {path.relative_to(ROOT)}")
        for word in BANNED:
            if word in text:
                errors.append(f"{path.relative_to(ROOT)}: contains {word!r}")
    index = (DOCS / "README.md").read_text(encoding="utf-8")
    for name in CURRENT_DOCS + DESIGN_DOCS:
        if name == "README.md":
            continue
        if name not in index:
            errors.append(f"docs/README.md does not index {name}")
    overview = (CONTRACTS / "00_overview.md").read_text(encoding="utf-8")
    for token in ("5560", "5561", "5562", "5563", "P4", "5564"):
        if token not in overview:
            errors.append(f"00_overview missing {token}")
    return {"ok": not errors, "checked": checked, "errors": errors}


def main() -> int:
    result = audit()
    print(f"checked={result['checked']} errors={len(result['errors'])}")
    for err in result["errors"]:
        print(" -", err)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
