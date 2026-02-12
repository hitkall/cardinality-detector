"""TSDB backend adapters."""

from cardinality_detector.adapters.base import TSDBAdapter, TSDBError, TSDBConnectionError
from cardinality_detector.adapters.registry import get_adapter, ADAPTER_REGISTRY

__all__ = [
    "TSDBAdapter",
    "TSDBError",
    "TSDBConnectionError",
    "get_adapter",
    "ADAPTER_REGISTRY",
]
