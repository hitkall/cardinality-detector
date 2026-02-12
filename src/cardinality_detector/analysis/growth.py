"""Series growth rate analysis."""

from __future__ import annotations

import time
from typing import Optional

from cardinality_detector.adapters.base import TSDBAdapter, TSDBError
from cardinality_detector.models.analysis import GrowthReport
from cardinality_detector.models.config import ThresholdConfig
from cardinality_detector.models.metrics import CardinalityExploder


async def _get_total_series_at(adapter: TSDBAdapter, timestamp: int) -> Optional[int]:
    """Get total active series count at a specific timestamp."""
    try:
        tsdb_status = await adapter.get_tsdb_status()
        if isinstance(tsdb_status, dict):
            # Prometheus-style TSDB status
            head_stats = tsdb_status.get("headStats", {})
            if head_stats:
                return int(head_stats.get("numSeries", 0))
            # Some backends return seriesCountByMetricName
            series_by_metric = tsdb_status.get("seriesCountByMetricName", [])
            if series_by_metric:
                return sum(int(item.get("value", 0)) for item in series_by_metric)
    except TSDBError:
        pass

    # Fallback: use count({__name__=~".+"}) query
    try:
        result = await adapter.query_instant('count({__name__=~".+"})')
        if result:
            return int(float(result[0].get("value", [0, "0"])[1]))
    except (TSDBError, IndexError, ValueError):
        pass

    return None


async def analyze_growth(
    adapter: TSDBAdapter,
    thresholds: ThresholdConfig,
    exploders: Optional[list[CardinalityExploder]] = None,
) -> GrowthReport:
    """Analyze series growth rate."""
    now = int(time.time())
    ago_24h = now - 86400

    total_now = await _get_total_series_at(adapter, now)
    total_24h_ago: Optional[int] = None
    growth_rate: Optional[float] = None

    # Try to get historical count via range query
    try:
        result = await adapter.query_range(
            query='count({__name__=~".+"})',
            start=str(ago_24h),
            end=str(now),
            step="1h",
        )
        if result and result[0].get("values"):
            values = result[0]["values"]
            if values:
                total_24h_ago = int(float(values[0][1]))
    except TSDBError:
        pass

    if total_now is not None and total_24h_ago is not None and total_24h_ago > 0:
        growth_rate = (total_now - total_24h_ago) / 24.0

    # Identify fastest growing metrics from exploders
    fastest: list[CardinalityExploder] = []
    if exploders:
        fastest = sorted(
            [e for e in exploders if e.growth_rate_per_hour is not None],
            key=lambda e: e.growth_rate_per_hour or 0,
            reverse=True,
        )[:10]

    return GrowthReport(
        total_series_now=total_now or 0,
        total_series_24h_ago=total_24h_ago,
        growth_rate_per_hour=growth_rate,
        fastest_growing=fastest,
    )
