"""Tests for adapter registry."""

from __future__ import annotations

import pytest

from cardinality_detector.adapters.registry import get_adapter
from cardinality_detector.adapters.prometheus import PrometheusAdapter
from cardinality_detector.adapters.mimir import MimirAdapter
from cardinality_detector.adapters.thanos import ThanosAdapter
from cardinality_detector.adapters.victoriametrics import VictoriaMetricsAdapter
from cardinality_detector.adapters.cortex import CortexAdapter
from cardinality_detector.models.config import BackendConfig, BackendType


@pytest.mark.parametrize(
    "backend_type,expected_class",
    [
        (BackendType.PROMETHEUS, PrometheusAdapter),
        (BackendType.MIMIR, MimirAdapter),
        (BackendType.THANOS, ThanosAdapter),
        (BackendType.VICTORIAMETRICS, VictoriaMetricsAdapter),
        (BackendType.CORTEX, CortexAdapter),
    ],
)
def test_get_adapter(backend_type: BackendType, expected_class: type) -> None:
    config = BackendConfig(name="test", type=backend_type, url="http://test:9090")
    adapter = get_adapter(config)
    assert isinstance(adapter, expected_class)


def test_get_adapter_unknown_type() -> None:
    config = BackendConfig(name="test", type=BackendType.PROMETHEUS, url="http://test:9090")
    # Monkey-patch to simulate unknown type
    config.type = "nonexistent"  # type: ignore[assignment]
    with pytest.raises(ValueError, match="Unknown backend type"):
        get_adapter(config)
