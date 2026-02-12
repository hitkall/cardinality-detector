"""Shared test fixtures."""

from __future__ import annotations

import pytest
import respx

from cardinality_detector.models.config import BackendConfig, BackendType, ThresholdConfig


@pytest.fixture
def prometheus_config() -> BackendConfig:
    return BackendConfig(
        name="test-prometheus",
        type=BackendType.PROMETHEUS,
        url="http://prometheus:9090",
        timeout=5.0,
    )


@pytest.fixture
def mimir_config() -> BackendConfig:
    return BackendConfig(
        name="test-mimir",
        type=BackendType.MIMIR,
        url="http://mimir:8080",
        tenant_id="test-tenant",
        timeout=5.0,
    )


@pytest.fixture
def thanos_config() -> BackendConfig:
    return BackendConfig(
        name="test-thanos",
        type=BackendType.THANOS,
        url="http://thanos:9090",
        timeout=5.0,
    )


@pytest.fixture
def vm_config() -> BackendConfig:
    return BackendConfig(
        name="test-vm",
        type=BackendType.VICTORIAMETRICS,
        url="http://vm:8428",
        timeout=5.0,
    )


@pytest.fixture
def cortex_config() -> BackendConfig:
    return BackendConfig(
        name="test-cortex",
        type=BackendType.CORTEX,
        url="http://cortex:8080",
        tenant_id="test-tenant",
        timeout=5.0,
    )


@pytest.fixture
def thresholds() -> ThresholdConfig:
    return ThresholdConfig(
        exploder_series_count=100,  # Low threshold for testing
        high_cardinality_label=50,
    )


@pytest.fixture
def mock_api():
    """respx mock context manager."""
    with respx.mock(assert_all_mocked=False) as mock:
        yield mock
