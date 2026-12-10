"""Coverage audit tests (2026-12-10)."""
from __future__ import annotations

import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.L5_cognition.framework.coverage import run_audit  # noqa: E402


def test_audit_covers_nine_classes():
    report = run_audit()
    assert len(report.covered_classes) == 9
    assert report.missing_classes == []
    print("       nine classes:", report.covered_classes)


def test_audit_covers_six_events():
    report = run_audit()
    assert len(report.event_sources) == 6
    print("       six events:", report.event_sources)


def test_route_and_operator_consistent():
    report = run_audit()
    assert report.route_ok
    assert report.operator_ok
    print("       route/operator audit passed")


def test_counterexamples_pass():
    report = run_audit()
    assert all(c.passed for c in report.counterexamples), report.to_dict()
    print("       counterexamples:", [c.name for c in report.counterexamples])


def test_matrix_is_six_by_nine():
    report = run_audit()
    assert len(report.matrix) == 54
    assert all(c.event and c.operator and c.destination for c in report.matrix)
    print("       matrix 6x9=54 cells")


def test_state_machine_properties():
    report = run_audit()
    assert report.properties.all(), report.properties.to_dict()
    print("       state-machine properties:", report.properties.to_dict())


def test_audit_is_declared_not_proof():
    report = run_audit()
    assert report.declared_only is True
    assert report.proof is False
    print("       declared_only=True, proof=False")


def test_report_is_machine_readable():
    report = run_audit()
    row = report.to_dict()
    assert row["passed"] is True
    assert "missing_classes" in row
    assert "matrix" in row
    assert "properties" in row
    print("       report passed:", row["passed"])


if __name__ == "__main__":
    test_audit_covers_nine_classes()
    test_audit_covers_six_events()
    test_route_and_operator_consistent()
    test_counterexamples_pass()
    test_matrix_is_six_by_nine()
    test_state_machine_properties()
    test_audit_is_declared_not_proof()
    test_report_is_machine_readable()
    print("\n8/8 passed")
