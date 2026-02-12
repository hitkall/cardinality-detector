"""Analysis result models."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from cardinality_detector.models.metrics import CardinalityExploder, MetricInfo
from cardinality_detector.models.score import HealthScore


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Recommendation(BaseModel):
    """An actionable recommendation."""

    severity: Severity
    title: str
    description: str
    metric_name: Optional[str] = None
    estimated_series_savings: Optional[int] = None


class CoverageReport(BaseModel):
    """RED/USE method coverage."""

    red_metrics_found: list[str] = Field(default_factory=list)
    use_metrics_found: list[str] = Field(default_factory=list)
    red_coverage_pct: float = 0.0
    use_coverage_pct: float = 0.0
    has_recording_rules: bool = False


class GrowthReport(BaseModel):
    """Series growth analysis."""

    total_series_now: int = 0
    total_series_24h_ago: Optional[int] = None
    growth_rate_per_hour: Optional[float] = None
    fastest_growing: list[CardinalityExploder] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    """Complete analysis result for a backend."""

    backend_name: str
    backend_type: str
    backend_url: str
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    total_metrics: int = 0
    total_series: int = 0
    exploders: list[CardinalityExploder] = Field(default_factory=list)
    unused_metrics: list[MetricInfo] = Field(default_factory=list)
    coverage: CoverageReport = Field(default_factory=CoverageReport)
    growth: GrowthReport = Field(default_factory=GrowthReport)
    health_score: HealthScore = Field(default_factory=HealthScore)
    recommendations: list[Recommendation] = Field(default_factory=list)
