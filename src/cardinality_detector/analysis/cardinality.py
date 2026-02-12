"""Cardinality exploder detection."""

from __future__ import annotations

import asyncio
from typing import Optional

from rich.progress import Progress, TaskID

from cardinality_detector.adapters.base import TSDBAdapter, TSDBError
from cardinality_detector.models.config import ThresholdConfig
from cardinality_detector.models.metrics import (
    CardinalityExploder,
    LabelAnalysis,
    MetricInfo,
)


async def _count_series(
    adapter: TSDBAdapter,
    metric_name: str,
    semaphore: asyncio.Semaphore,
) -> tuple[str, int]:
    """Count series for a single metric, respecting the concurrency semaphore."""
    async with semaphore:
        try:
            count = await adapter.get_series_count(metric_name)
            return metric_name, count
        except TSDBError:
            return metric_name, 0


async def _analyze_labels(
    adapter: TSDBAdapter,
    metric_name: str,
    semaphore: asyncio.Semaphore,
    thresholds: ThresholdConfig,
) -> list[LabelAnalysis]:
    """Analyze label cardinality for a single metric."""
    analyses: list[LabelAnalysis] = []
    async with semaphore:
        try:
            # Get all label names for this metric from a sample series
            result = await adapter.query_instant(f"{metric_name}{{}}[0s]")
            if not result:
                result = await adapter.query_instant(metric_name)

            label_names: set[str] = set()
            for series in result[:1]:
                metric = series.get("metric", {})
                label_names = {k for k in metric.keys() if k != "__name__"}

            for label in sorted(label_names):
                values = await adapter.get_label_values(label, metric_name)
                sample = values[:10]
                analyses.append(
                    LabelAnalysis(
                        label_name=label,
                        cardinality=len(values),
                        sample_values=sample,
                    )
                )
        except TSDBError:
            pass
    return analyses


def _make_recommendation(exploder: CardinalityExploder, thresholds: ThresholdConfig) -> str:
    """Generate an actionable recommendation for an exploder."""
    if exploder.primary_exploding_label:
        label = exploder.primary_exploding_label
        count = exploder.metric.series_count
        return (
            f"Label '{label}' is the primary cardinality driver for "
            f"'{exploder.metric.name}' ({count:,} series). "
            f"Consider dropping or aggregating this label via relabeling rules, "
            f"or use recording rules to pre-aggregate."
        )
    return (
        f"Metric '{exploder.metric.name}' has {exploder.metric.series_count:,} series. "
        f"Review label cardinality and consider relabeling or dropping high-cardinality labels."
    )


async def detect_exploders(
    adapter: TSDBAdapter,
    thresholds: ThresholdConfig,
    progress: Optional[Progress] = None,
    task_id: Optional[TaskID] = None,
) -> list[CardinalityExploder]:
    """Detect cardinality exploders across all metrics."""
    semaphore = asyncio.Semaphore(adapter.config.concurrency)

    metric_names = await adapter.get_metric_names()
    if progress and task_id is not None:
        progress.update(task_id, total=len(metric_names))

    # Concurrently count series for all metrics
    tasks = [_count_series(adapter, name, semaphore) for name in metric_names]
    results = await asyncio.gather(*tasks)

    if progress and task_id is not None:
        progress.update(task_id, completed=len(metric_names))

    # Identify exploders
    exploders: list[CardinalityExploder] = []
    for name, count in results:
        if count >= thresholds.exploder_series_count:
            metric = MetricInfo(name=name, series_count=count)

            # Drill into label cardinality for flagged metrics
            label_analysis = await _analyze_labels(adapter, name, semaphore, thresholds)

            primary_label: str | None = None
            if label_analysis:
                highest = max(label_analysis, key=lambda la: la.cardinality)
                if highest.cardinality >= thresholds.high_cardinality_label:
                    primary_label = highest.label_name

            exploder = CardinalityExploder(
                metric=metric,
                label_analysis=label_analysis,
                primary_exploding_label=primary_label,
            )
            exploder.recommendation = _make_recommendation(exploder, thresholds)
            exploders.append(exploder)

    # Sort by series count descending
    exploders.sort(key=lambda e: e.metric.series_count, reverse=True)
    return exploders
