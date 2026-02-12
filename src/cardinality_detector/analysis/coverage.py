"""RED/USE method coverage detection."""

from __future__ import annotations

import re

from cardinality_detector.adapters.base import TSDBAdapter, TSDBError
from cardinality_detector.models.analysis import CoverageReport
from cardinality_detector.models.config import ThresholdConfig

# RED method patterns (Rate, Errors, Duration)
RED_PATTERNS = [
    re.compile(r".*_request_duration.*"),
    re.compile(r".*_request_total$"),
    re.compile(r".*_requests_total$"),
    re.compile(r".*_error_total$"),
    re.compile(r".*_errors_total$"),
    re.compile(r".*_request_count$"),
    re.compile(r".*_duration_seconds.*"),
    re.compile(r".*_latency.*"),
]

# USE method patterns (Utilization, Saturation, Errors)
USE_PATTERNS = [
    re.compile(r".*_utilization$"),
    re.compile(r".*_usage_.*"),
    re.compile(r".*_saturation$"),
    re.compile(r".*_queue_length$"),
    re.compile(r".*_cpu_.*"),
    re.compile(r".*_memory_.*"),
    re.compile(r".*_disk_.*"),
    re.compile(r".*_network_.*"),
    re.compile(r"node_cpu_.*"),
    re.compile(r"node_memory_.*"),
    re.compile(r"container_cpu_.*"),
    re.compile(r"container_memory_.*"),
]

# Expected RED categories
RED_CATEGORIES = {"rate", "errors", "duration"}
USE_CATEGORIES = {"utilization", "saturation", "errors"}


def _classify_red(name: str) -> str | None:
    """Classify a metric into a RED category."""
    lower = name.lower()
    if "duration" in lower or "latency" in lower:
        return "duration"
    if "error" in lower:
        return "errors"
    if "request" in lower or "rate" in lower:
        return "rate"
    return None


def _classify_use(name: str) -> str | None:
    """Classify a metric into a USE category."""
    lower = name.lower()
    if "utilization" in lower or "usage" in lower or "cpu" in lower or "memory" in lower:
        return "utilization"
    if "saturation" in lower or "queue" in lower:
        return "saturation"
    if "error" in lower:
        return "errors"
    return None


async def analyze_coverage(
    adapter: TSDBAdapter,
    thresholds: ThresholdConfig,
    metric_names: list[str] | None = None,
) -> CoverageReport:
    """Analyze RED/USE method coverage."""
    if metric_names is None:
        try:
            metric_names = await adapter.get_metric_names()
        except TSDBError:
            return CoverageReport()

    red_found: list[str] = []
    use_found: list[str] = []
    red_categories_present: set[str] = set()
    use_categories_present: set[str] = set()

    for name in metric_names:
        for pattern in RED_PATTERNS:
            if pattern.match(name):
                red_found.append(name)
                cat = _classify_red(name)
                if cat:
                    red_categories_present.add(cat)
                break

        for pattern in USE_PATTERNS:
            if pattern.match(name):
                use_found.append(name)
                cat = _classify_use(name)
                if cat:
                    use_categories_present.add(cat)
                break

    red_pct = len(red_categories_present) / len(RED_CATEGORIES) * 100 if RED_CATEGORIES else 0
    use_pct = len(use_categories_present) / len(USE_CATEGORIES) * 100 if USE_CATEGORIES else 0

    # Detect recording rules (heuristic: metrics without _ prefix that end in :)
    has_recording_rules = any(":" in name for name in metric_names)

    return CoverageReport(
        red_metrics_found=red_found[:50],
        use_metrics_found=use_found[:50],
        red_coverage_pct=red_pct,
        use_coverage_pct=use_pct,
        has_recording_rules=has_recording_rules,
    )
