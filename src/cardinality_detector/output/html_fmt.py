"""HTML output formatter using Jinja2."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from cardinality_detector.models.analysis import AnalysisResult

TEMPLATES_DIR = Path(__file__).parent / "templates"


def format_html(result: AnalysisResult) -> str:
    """Format analysis result as styled HTML."""
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=True,
    )
    template = env.get_template("report.html.j2")
    return template.render(result=result)
