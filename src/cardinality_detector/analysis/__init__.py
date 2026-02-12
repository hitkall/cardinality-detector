"""Analysis engine for cardinality detection."""

from cardinality_detector.analysis.cardinality import detect_exploders
from cardinality_detector.analysis.unused import detect_unused_metrics
from cardinality_detector.analysis.growth import analyze_growth
from cardinality_detector.analysis.coverage import analyze_coverage
from cardinality_detector.analysis.scorer import compute_health_score

__all__ = [
    "detect_exploders",
    "detect_unused_metrics",
    "analyze_growth",
    "analyze_coverage",
    "compute_health_score",
]
