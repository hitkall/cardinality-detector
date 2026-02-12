"""Prometheus exposition format output."""

from __future__ import annotations

from cardinality_detector.models.analysis import AnalysisResult


def format_prometheus(result: AnalysisResult) -> str:
    """Format analysis result as Prometheus exposition format for self-monitoring."""
    lines: list[str] = []
    backend = result.backend_name

    # Health score
    lines.append("# HELP cardinality_detector_health_score Health score (0-100)")
    lines.append("# TYPE cardinality_detector_health_score gauge")
    lines.append(
        f'cardinality_detector_health_score{{backend="{backend}"}} {result.health_score.score}'
    )

    # Total series
    lines.append("# HELP cardinality_detector_total_series Total active series count")
    lines.append("# TYPE cardinality_detector_total_series gauge")
    lines.append(
        f'cardinality_detector_total_series{{backend="{backend}"}} {result.total_series}'
    )

    # Total metrics
    lines.append("# HELP cardinality_detector_total_metrics Total metric name count")
    lines.append("# TYPE cardinality_detector_total_metrics gauge")
    lines.append(
        f'cardinality_detector_total_metrics{{backend="{backend}"}} {result.total_metrics}'
    )

    # Exploders count
    lines.append("# HELP cardinality_detector_exploders_count Number of cardinality exploders")
    lines.append("# TYPE cardinality_detector_exploders_count gauge")
    lines.append(
        f'cardinality_detector_exploders_count{{backend="{backend}"}} {len(result.exploders)}'
    )

    # Unused metrics count
    lines.append("# HELP cardinality_detector_unused_count Number of unused metrics")
    lines.append("# TYPE cardinality_detector_unused_count gauge")
    lines.append(
        f'cardinality_detector_unused_count{{backend="{backend}"}} {len(result.unused_metrics)}'
    )

    # Per-exploder series counts
    lines.append(
        "# HELP cardinality_detector_exploder_series Series count per cardinality exploder"
    )
    lines.append("# TYPE cardinality_detector_exploder_series gauge")
    for exp in result.exploders:
        lines.append(
            f'cardinality_detector_exploder_series{{backend="{backend}",'
            f'metric="{exp.metric.name}"}} {exp.metric.series_count}'
        )

    # Growth rate
    if result.growth.growth_rate_per_hour is not None:
        lines.append(
            "# HELP cardinality_detector_growth_rate_per_hour Series growth rate per hour"
        )
        lines.append("# TYPE cardinality_detector_growth_rate_per_hour gauge")
        lines.append(
            f'cardinality_detector_growth_rate_per_hour{{backend="{backend}"}} '
            f"{result.growth.growth_rate_per_hour}"
        )

    # Coverage
    lines.append("# HELP cardinality_detector_red_coverage_pct RED method coverage percentage")
    lines.append("# TYPE cardinality_detector_red_coverage_pct gauge")
    lines.append(
        f'cardinality_detector_red_coverage_pct{{backend="{backend}"}} '
        f"{result.coverage.red_coverage_pct}"
    )

    lines.append("# HELP cardinality_detector_use_coverage_pct USE method coverage percentage")
    lines.append("# TYPE cardinality_detector_use_coverage_pct gauge")
    lines.append(
        f'cardinality_detector_use_coverage_pct{{backend="{backend}"}} '
        f"{result.coverage.use_coverage_pct}"
    )

    return "\n".join(lines) + "\n"
