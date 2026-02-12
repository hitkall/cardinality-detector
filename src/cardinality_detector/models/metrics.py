"""Metric-related models."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class MetricType(str, Enum):
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"
    UNKNOWN = "unknown"


class MetricInfo(BaseModel):
    """Basic information about a metric."""

    name: str
    type: MetricType = MetricType.UNKNOWN
    help: str = ""
    series_count: int = 0
    label_names: list[str] = Field(default_factory=list)


class LabelAnalysis(BaseModel):
    """Cardinality analysis of a single label on a metric."""

    label_name: str
    cardinality: int = Field(description="Number of unique values")
    sample_values: list[str] = Field(
        default_factory=list,
        description="Sample of label values (up to 10)",
    )


class CardinalityExploder(BaseModel):
    """A metric flagged as a cardinality exploder."""

    metric: MetricInfo
    label_analysis: list[LabelAnalysis] = Field(default_factory=list)
    primary_exploding_label: Optional[str] = Field(
        default=None,
        description="The label contributing most to cardinality",
    )
    growth_rate_per_hour: Optional[float] = Field(
        default=None,
        description="Series growth rate per hour over the analysis window",
    )
    estimated_daily_cost_series: Optional[int] = Field(
        default=None,
        description="Estimated new series per day at current growth rate",
    )
    recommendation: str = Field(
        default="",
        description="Actionable recommendation to reduce cardinality",
    )
