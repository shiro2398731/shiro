"""External case + evidence-matrix tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.counterexamples import (  # noqa: E402
    external_cases, validate_case,
)
from src.L5_cognition.framework.coverage import coverage_matrix  # noqa: E402


def test_external_cases_have_required_fields():
    cases = external_cases()
    assert len(cases) == 5
    for case in cases:
        assert validate_case(case) == [], validate_case(case)
        assert case.source
        assert case.verified is False
    print("       external cases: 5, required fields complete, unverified")


def test_matrix_marks_tested_and_counterexample_but_not_verified():
    rows = coverage_matrix()
    assert len(rows) == 54
    assert any(r.has_semantic_test for r in rows)
    assert any(r.has_counterexample for r in rows)
    assert all(not r.semantic_verified for r in rows)
    print("       matrix tested/counterexample filled; verified still false")


def test_matrix_evidence_counts():
    rows = coverage_matrix()
    tested = sum(1 for r in rows if r.has_semantic_test)
    counter = sum(1 for r in rows if r.has_counterexample)
    verified = sum(1 for r in rows if r.semantic_verified)
    assert tested > 0 and counter > 0 and verified == 0
    print("       evidence counts:", tested, counter, verified)


if __name__ == "__main__":
    test_external_cases_have_required_fields()
    test_matrix_marks_tested_and_counterexample_but_not_verified()
    test_matrix_evidence_counts()
    print("\n3/3 passed")
