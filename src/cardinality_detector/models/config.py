"""Configuration models."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class BackendType(str, Enum):
    PROMETHEUS = "prometheus"
    MIMIR = "mimir"
    THANOS = "thanos"
    VICTORIAMETRICS = "victoriametrics"
    CORTEX = "cortex"


class ThresholdConfig(BaseModel):
    """Thresholds for cardinality analysis."""

    exploder_series_count: int = Field(
        default=10000,
        description="Series count above which a metric is flagged as an exploder",
    )
    exploder_growth_rate: float = Field(
        default=0.1,
        description="Growth rate per hour above which a metric is flagged",
    )
    unused_query_days: int = Field(
        default=30,
        description="Days without queries before a metric is considered unused",
    )
    high_cardinality_label: int = Field(
        default=1000,
        description="Label cardinality above which is considered high",
    )
    warning_total_series: int = Field(
        default=1_000_000,
        description="Total series count for warning threshold",
    )
    critical_total_series: int = Field(
        default=5_000_000,
        description="Total series count for critical threshold",
    )


class BackendConfig(BaseModel):
    """Configuration for a single TSDB backend."""

    name: str = Field(description="Human-readable name for this backend")
    type: BackendType = Field(description="Backend type")
    url: str = Field(description="Base URL for the backend HTTP API")
    tenant_id: Optional[str] = Field(
        default=None,
        description="Tenant ID for multi-tenant backends (Mimir, Cortex)",
    )
    headers: dict[str, str] = Field(
        default_factory=dict,
        description="Additional HTTP headers",
    )
    timeout: float = Field(default=30.0, description="Request timeout in seconds")
    tls_skip_verify: bool = Field(default=False, description="Skip TLS verification")
    concurrency: int = Field(
        default=10,
        description="Max concurrent API requests",
    )


class AppConfig(BaseModel):
    """Top-level application configuration."""

    backends: list[BackendConfig] = Field(default_factory=list)
    thresholds: ThresholdConfig = Field(default_factory=ThresholdConfig)
    default_output_format: str = Field(default="markdown")
    watch_interval_seconds: int = Field(default=300)
