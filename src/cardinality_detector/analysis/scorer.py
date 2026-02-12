"""Health score calculator."""

from __future__ import annotations

from cardinality_detector.models.analysis import AnalysisResult
from cardinality_detector.models.config import ThresholdConfig
from cardinality_detector.models.score import HealthScore, ScoreBonus, ScoreDeduction


def compute_health_score(
    result: AnalysisResult,
    thresholds: ThresholdConfig,
) -> HealthScore:
    """Compute a health score (0-100) based on the analysis result."""
    deductions: list[ScoreDeduction] = []
    bonuses: list[ScoreBonus] = []

    # --- Deductions ---

    # Total series thresholds
    if result.total_series >= thresholds.critical_total_series:
        deductions.append(
            ScoreDeduction(
                reason="Critical total series count",
                points=25,
                detail=f"{result.total_series:,} series exceeds critical threshold "
                f"({thresholds.critical_total_series:,})",
            )
        )
    elif result.total_series >= thresholds.warning_total_series:
        deductions.append(
            ScoreDeduction(
                reason="High total series count",
                points=10,
                detail=f"{result.total_series:,} series exceeds warning threshold "
                f"({thresholds.warning_total_series:,})",
            )
        )

    # Cardinality exploders
    num_exploders = len(result.exploders)
    if num_exploders > 0:
        points = min(30, num_exploders * 5)
        deductions.append(
            ScoreDeduction(
                reason="Cardinality exploders detected",
                points=points,
                detail=f"{num_exploders} metric(s) exceed the series count threshold "
                f"({thresholds.exploder_series_count:,})",
            )
        )

    # Unused metrics
    num_unused = len(result.unused_metrics)
    if num_unused > 0:
        pct_unused = (num_unused / max(result.total_metrics, 1)) * 100
        points = min(15, pct_unused / 5)
        deductions.append(
            ScoreDeduction(
                reason="Unused metrics detected",
                points=points,
                detail=f"{num_unused} metric(s) ({pct_unused:.1f}%) appear unused",
            )
        )

    # High growth rate
    growth = result.growth
    if growth.growth_rate_per_hour is not None and growth.growth_rate_per_hour > 100:
        points = min(15, growth.growth_rate_per_hour / 100)
        deductions.append(
            ScoreDeduction(
                reason="High series growth rate",
                points=points,
                detail=f"Growing at {growth.growth_rate_per_hour:.0f} series/hour",
            )
        )

    # --- Bonuses ---

    # Good RED coverage
    coverage = result.coverage
    if coverage.red_coverage_pct >= 100:
        bonuses.append(
            ScoreBonus(
                reason="Full RED method coverage",
                points=5,
                detail="All RED method categories (rate, errors, duration) are present",
            )
        )

    # Good USE coverage
    if coverage.use_coverage_pct >= 100:
        bonuses.append(
            ScoreBonus(
                reason="Full USE method coverage",
                points=5,
                detail="All USE method categories (utilization, saturation, errors) are present",
            )
        )

    # Recording rules in use
    if coverage.has_recording_rules:
        bonuses.append(
            ScoreBonus(
                reason="Recording rules detected",
                points=3,
                detail="Recording rules help pre-aggregate and reduce query-time cardinality",
            )
        )

    # No exploders at all
    if num_exploders == 0:
        bonuses.append(
            ScoreBonus(
                reason="No cardinality exploders",
                points=5,
                detail="All metrics are within the series count threshold",
            )
        )

    score = HealthScore(deductions=deductions, bonuses=bonuses)
    score.compute()

    # Generate summary
    score.summary = (
        f"Health score: {score.score:.0f}/100 (Grade {score.grade.value}). "
        f"{result.total_metrics:,} metrics, {result.total_series:,} total series, "
        f"{num_exploders} exploder(s), {num_unused} unused metric(s)."
    )
    return score
