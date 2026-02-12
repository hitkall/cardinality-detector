"""Tests for Pydantic models."""

from __future__ import annotations

import pytest

from cardinality_detector.models.config import AppConfig, BackendConfig, BackendType, ThresholdConfig
from cardinality_detector.models.metrics import CardinalityExploder, LabelAnalysis, MetricInfo, MetricType
from cardinality_detector.models.score import Grade, HealthScore, ScoreBonus, ScoreDeduction


def test_backend_config_defaults() -> None:
    config = BackendConfig(name="test", type=BackendType.PROMETHEUS, url="http://localhost:9090")
    assert config.timeout == 30.0
    assert config.concurrency == 10
    assert config.tls_skip_verify is False
    assert config.tenant_id is None


def test_threshold_defaults() -> None:
    t = ThresholdConfig()
    assert t.exploder_series_count == 10000
    assert t.warning_total_series == 1_000_000
    assert t.critical_total_series == 5_000_000


def test_app_config_from_dict() -> None:
    data = {
        "backends": [
            {"name": "prom", "type": "prometheus", "url": "http://localhost:9090"}
        ],
        "thresholds": {"exploder_series_count": 5000},
    }
    config = AppConfig.model_validate(data)
    assert len(config.backends) == 1
    assert config.thresholds.exploder_series_count == 5000


def test_metric_info() -> None:
    m = MetricInfo(name="test_metric", type=MetricType.COUNTER, series_count=42)
    assert m.name == "test_metric"
    assert m.type == MetricType.COUNTER


def test_label_analysis() -> None:
    la = LabelAnalysis(label_name="pod", cardinality=500, sample_values=["a", "b"])
    assert la.cardinality == 500


def test_health_score_compute() -> None:
    score = HealthScore(
        deductions=[ScoreDeduction(reason="test", points=20)],
        bonuses=[ScoreBonus(reason="bonus", points=5)],
    )
    score.compute()
    assert score.score == 85.0
    assert score.grade == Grade.B


def test_health_score_clamped_low() -> None:
    score = HealthScore(
        deductions=[ScoreDeduction(reason="big", points=200)],
    )
    score.compute()
    assert score.score == 0.0
    assert score.grade == Grade.F


def test_health_score_clamped_high() -> None:
    score = HealthScore(
        bonuses=[ScoreBonus(reason="big", points=200)],
    )
    score.compute()
    assert score.score == 100.0
    assert score.grade == Grade.A
