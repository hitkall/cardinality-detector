"""Tests for coverage analysis."""

from __future__ import annotations

import pytest

from cardinality_detector.analysis.coverage import analyze_coverage, _classify_red, _classify_use
from cardinality_detector.models.config import ThresholdConfig


@pytest.fixture
def thresholds() -> ThresholdConfig:
    return ThresholdConfig()


@pytest.mark.asyncio
async def test_red_detection(thresholds: ThresholdConfig) -> None:
    metrics = [
        "http_request_duration_seconds_bucket",
        "http_requests_total",
        "http_request_errors_total",
        "go_goroutines",
    ]
    # Pass metric_names directly to avoid calling adapter
    result = await analyze_coverage(None, thresholds, metric_names=metrics)  # type: ignore[arg-type]
    assert len(result.red_metrics_found) == 3
    assert result.red_coverage_pct == 100.0


@pytest.mark.asyncio
async def test_use_detection(thresholds: ThresholdConfig) -> None:
    metrics = [
        "node_cpu_seconds_total",
        "node_memory_MemTotal_bytes",
        "node_disk_io_time_seconds_total",
        "container_memory_usage_bytes",
    ]
    result = await analyze_coverage(None, thresholds, metric_names=metrics)  # type: ignore[arg-type]
    assert len(result.use_metrics_found) >= 3


@pytest.mark.asyncio
async def test_recording_rules_detected(thresholds: ThresholdConfig) -> None:
    metrics = ["job:http_requests:rate5m", "regular_metric"]
    result = await analyze_coverage(None, thresholds, metric_names=metrics)  # type: ignore[arg-type]
    assert result.has_recording_rules is True


@pytest.mark.asyncio
async def test_no_recording_rules(thresholds: ThresholdConfig) -> None:
    metrics = ["http_requests_total", "up"]
    result = await analyze_coverage(None, thresholds, metric_names=metrics)  # type: ignore[arg-type]
    assert result.has_recording_rules is False


def test_classify_red() -> None:
    assert _classify_red("http_request_duration_seconds") == "duration"
    assert _classify_red("http_requests_total") == "rate"
    assert _classify_red("http_errors_total") == "errors"
    assert _classify_red("go_goroutines") is None


def test_classify_use() -> None:
    assert _classify_use("node_cpu_seconds_total") == "utilization"
    assert _classify_use("some_queue_length") == "saturation"
    assert _classify_use("disk_errors") == "errors"
    assert _classify_use("up") is None
