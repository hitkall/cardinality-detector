"""Tests for health score calculator."""

from __future__ import annotations

import pytest

from cardinality_detector.analysis.scorer import compute_health_score
from cardinality_detector.models.analysis import AnalysisResult, CoverageReport, GrowthReport
from cardinality_detector.models.config import ThresholdConfig
from cardinality_detector.models.metrics import CardinalityExploder, MetricInfo
from cardinality_detector.models.score import Grade


def _make_result(**kwargs) -> AnalysisResult:
    defaults = dict(
        backend_name="test",
        backend_type="prometheus",
        backend_url="http://test:9090",
        total_metrics=100,
        total_series=50000,
    )
    defaults.update(kwargs)
    return AnalysisResult(**defaults)


def _make_exploder(name: str, count: int) -> CardinalityExploder:
    return CardinalityExploder(metric=MetricInfo(name=name, series_count=count))


@pytest.fixture
def thresholds() -> ThresholdConfig:
    return ThresholdConfig()


def test_perfect_score(thresholds: ThresholdConfig) -> None:
    result = _make_result()
    score = compute_health_score(result, thresholds)
    # No exploders bonus (+5), but no other issues
    assert score.score > 90
    assert score.grade == Grade.A


def test_exploders_reduce_score(thresholds: ThresholdConfig) -> None:
    result = _make_result(
        exploders=[_make_exploder(f"metric_{i}", 20000) for i in range(3)]
    )
    score = compute_health_score(result, thresholds)
    assert score.score < 100
    assert any("exploder" in d.reason.lower() for d in score.deductions)


def test_critical_series_count(thresholds: ThresholdConfig) -> None:
    result = _make_result(total_series=6_000_000)
    score = compute_health_score(result, thresholds)
    assert any("critical" in d.reason.lower() for d in score.deductions)
    assert score.score <= 80


def test_warning_series_count(thresholds: ThresholdConfig) -> None:
    result = _make_result(total_series=2_000_000)
    score = compute_health_score(result, thresholds)
    assert any("high total" in d.reason.lower() for d in score.deductions)


def test_unused_metrics_reduce_score(thresholds: ThresholdConfig) -> None:
    unused = [MetricInfo(name=f"unused_{i}") for i in range(50)]
    result = _make_result(unused_metrics=unused)
    score = compute_health_score(result, thresholds)
    assert any("unused" in d.reason.lower() for d in score.deductions)


def test_red_coverage_bonus(thresholds: ThresholdConfig) -> None:
    result = _make_result(
        coverage=CoverageReport(red_coverage_pct=100.0)
    )
    score = compute_health_score(result, thresholds)
    assert any("RED" in b.reason for b in score.bonuses)


def test_recording_rules_bonus(thresholds: ThresholdConfig) -> None:
    result = _make_result(
        coverage=CoverageReport(has_recording_rules=True)
    )
    score = compute_health_score(result, thresholds)
    assert any("recording" in b.reason.lower() for b in score.bonuses)


def test_score_clamped_to_0_100(thresholds: ThresholdConfig) -> None:
    result = _make_result(
        total_series=10_000_000,
        exploders=[_make_exploder(f"m_{i}", 100000) for i in range(10)],
        unused_metrics=[MetricInfo(name=f"u_{i}") for i in range(100)],
        growth=GrowthReport(total_series_now=10_000_000, growth_rate_per_hour=10000),
    )
    score = compute_health_score(result, thresholds)
    assert 0 <= score.score <= 100


def test_grade_assignments() -> None:
    from cardinality_detector.models.score import HealthScore

    assert HealthScore._score_to_grade(95) == Grade.A
    assert HealthScore._score_to_grade(80) == Grade.B
    assert HealthScore._score_to_grade(65) == Grade.C
    assert HealthScore._score_to_grade(45) == Grade.D
    assert HealthScore._score_to_grade(30) == Grade.F
