"""Tests for output formatters."""

from __future__ import annotations

import json

import pytest

from cardinality_detector.models.analysis import AnalysisResult, CoverageReport, GrowthReport
from cardinality_detector.models.metrics import CardinalityExploder, MetricInfo
from cardinality_detector.models.score import HealthScore, Grade
from cardinality_detector.output.json_fmt import format_json
from cardinality_detector.output.markdown_fmt import format_markdown
from cardinality_detector.output.html_fmt import format_html
from cardinality_detector.output.prometheus_fmt import format_prometheus


@pytest.fixture
def sample_result() -> AnalysisResult:
    return AnalysisResult(
        backend_name="test-prom",
        backend_type="prometheus",
        backend_url="http://localhost:9090",
        total_metrics=500,
        total_series=100000,
        exploders=[
            CardinalityExploder(
                metric=MetricInfo(name="http_requests_total", series_count=50000),
                primary_exploding_label="path",
                recommendation="Drop the path label",
            )
        ],
        unused_metrics=[MetricInfo(name="old_metric")],
        coverage=CoverageReport(red_coverage_pct=66.7, use_coverage_pct=33.3),
        growth=GrowthReport(total_series_now=100000, total_series_24h_ago=95000, growth_rate_per_hour=208.3),
        health_score=HealthScore(
            score=72, grade=Grade.B, summary="Health score: 72/100 (Grade B)."
        ),
    )


def test_json_format(sample_result: AnalysisResult) -> None:
    output = format_json(sample_result)
    data = json.loads(output)
    assert data["backend_name"] == "test-prom"
    assert data["total_series"] == 100000
    assert len(data["exploders"]) == 1


def test_markdown_format(sample_result: AnalysisResult) -> None:
    output = format_markdown(sample_result)
    assert "# Cardinality Analysis: test-prom" in output
    assert "http_requests_total" in output
    assert "old_metric" in output
    assert "72/100" in output


def test_html_format(sample_result: AnalysisResult) -> None:
    output = format_html(sample_result)
    assert "<!DOCTYPE html>" in output
    assert "test-prom" in output
    assert "http_requests_total" in output


def test_prometheus_format(sample_result: AnalysisResult) -> None:
    output = format_prometheus(sample_result)
    assert 'cardinality_detector_health_score{backend="test-prom"} 72' in output
    assert 'cardinality_detector_total_series{backend="test-prom"} 100000' in output
    assert 'cardinality_detector_exploder_series{backend="test-prom",metric="http_requests_total"} 50000' in output
    assert "growth_rate_per_hour" in output
