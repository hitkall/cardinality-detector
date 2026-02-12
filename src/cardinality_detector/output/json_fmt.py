"""JSON output formatter."""

from __future__ import annotations

from cardinality_detector.models.analysis import AnalysisResult


def format_json(result: AnalysisResult) -> str:
    """Format analysis result as pretty-printed JSON."""
    return result.model_dump_json(indent=2)
