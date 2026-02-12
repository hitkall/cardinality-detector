"""Output formatters."""

from cardinality_detector.output.json_fmt import format_json
from cardinality_detector.output.markdown_fmt import format_markdown
from cardinality_detector.output.html_fmt import format_html
from cardinality_detector.output.prometheus_fmt import format_prometheus

FORMATTERS = {
    "json": format_json,
    "markdown": format_markdown,
    "html": format_html,
    "prometheus": format_prometheus,
}

__all__ = [
    "format_json",
    "format_markdown",
    "format_html",
    "format_prometheus",
    "FORMATTERS",
]
