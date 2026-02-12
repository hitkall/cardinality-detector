"""Adapter registry - lookup adapters by backend type name."""

from __future__ import annotations

from typing import Type

from cardinality_detector.adapters.base import TSDBAdapter
from cardinality_detector.adapters.cortex import CortexAdapter
from cardinality_detector.adapters.mimir import MimirAdapter
from cardinality_detector.adapters.prometheus import PrometheusAdapter
from cardinality_detector.adapters.thanos import ThanosAdapter
from cardinality_detector.adapters.victoriametrics import VictoriaMetricsAdapter
from cardinality_detector.models.config import BackendConfig, BackendType

ADAPTER_REGISTRY: dict[str, Type[TSDBAdapter]] = {
    BackendType.PROMETHEUS: PrometheusAdapter,
    BackendType.MIMIR: MimirAdapter,
    BackendType.THANOS: ThanosAdapter,
    BackendType.VICTORIAMETRICS: VictoriaMetricsAdapter,
    BackendType.CORTEX: CortexAdapter,
}


def get_adapter(config: BackendConfig) -> TSDBAdapter:
    """Create an adapter instance for the given backend config."""
    adapter_cls = ADAPTER_REGISTRY.get(config.type)
    if adapter_cls is None:
        raise ValueError(
            f"Unknown backend type: {config.type}. "
            f"Supported: {', '.join(ADAPTER_REGISTRY.keys())}"
        )
    return adapter_cls(config)
