"""Unused / low-value metric detection."""

from __future__ import annotations

import asyncio
import time
from typing import Optional

from rich.progress import Progress, TaskID

from cardinality_detector.adapters.base import TSDBAdapter, TSDBError
from cardinality_detector.models.config import ThresholdConfig
from cardinality_detector.models.metrics import MetricInfo


async def _check_variance(
    adapter: TSDBAdapter,
    metric_name: str,
    semaphore: asyncio.Semaphore,
    lookback_hours: int = 24,
) -> tuple[str, bool]:
    """Check if a metric has zero variance over the lookback period."""
    async with semaphore:
        try:
            now = int(time.time())
            start = str(now - lookback_hours * 3600)
            end = str(now)
            result = await adapter.query_range(
                query=f"count(changes({metric_name}[1h])>0)",
                start=start,
                end=end,
                step="1h",
            )
            if not result:
                return metric_name, True  # No data = likely unused
            # Check if all values are 0
            for series in result:
                for _ts, val in series.get("values", []):
                    if float(val) > 0:
                        return metric_name, False
            return metric_name, True
        except TSDBError:
            return metric_name, False  # Can't determine, assume active


async def detect_unused_metrics(
    adapter: TSDBAdapter,
    thresholds: ThresholdConfig,
    metric_names: Optional[list[str]] = None,
    progress: Optional[Progress] = None,
    task_id: Optional[TaskID] = None,
) -> list[MetricInfo]:
    """Detect metrics with zero variance (likely unused)."""
    semaphore = asyncio.Semaphore(adapter.config.concurrency)

    if metric_names is None:
        metric_names = await adapter.get_metric_names()

    if progress and task_id is not None:
        progress.update(task_id, total=len(metric_names))

    tasks = [_check_variance(adapter, name, semaphore) for name in metric_names]
    results = await asyncio.gather(*tasks)

    if progress and task_id is not None:
        progress.update(task_id, completed=len(metric_names))

    unused: list[MetricInfo] = []
    for name, is_unused in results:
        if is_unused:
            unused.append(MetricInfo(name=name))

    unused.sort(key=lambda m: m.name)
    return unused
