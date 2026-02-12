"""Report command - re-render a previous analysis in a different format."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from cardinality_detector.models.analysis import AnalysisResult
from cardinality_detector.output import FORMATTERS

console = Console()


def report_command(
    input_file: Path = typer.Argument(..., help="Path to a previous analysis JSON file"),
    output_format: str = typer.Option(
        "markdown", "--format", "-f", help="Output format: json, markdown, html, prometheus"
    ),
    output_file: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file path"),
) -> None:
    """Re-render a previous analysis result in a different format."""
    if not input_file.exists():
        console.print(f"[red]File not found: {input_file}[/red]")
        raise typer.Exit(1)

    try:
        data = input_file.read_text()
        result = AnalysisResult.model_validate_json(data)
    except Exception as exc:
        console.print(f"[red]Failed to parse analysis file: {exc}[/red]")
        raise typer.Exit(1)

    formatter = FORMATTERS.get(output_format)
    if not formatter:
        console.print(
            f"[red]Unknown format: {output_format}. "
            f"Available: {', '.join(FORMATTERS.keys())}[/red]"
        )
        raise typer.Exit(1)

    output = formatter(result)

    if output_file:
        output_file.write_text(output)
        console.print(f"Report written to [cyan]{output_file}[/cyan]")
    else:
        console.print(output)
