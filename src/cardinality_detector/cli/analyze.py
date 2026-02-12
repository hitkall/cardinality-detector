"""Analyze command - run full cardinality analysis."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from cardinality_detector.adapters.base import TSDBError
from cardinality_detector.adapters.registry import get_adapter
from cardinality_detector.analysis.cardinality import detect_exploders
from cardinality_detector.analysis.coverage import analyze_coverage
from cardinality_detector.analysis.growth import analyze_growth
from cardinality_detector.analysis.scorer import compute_health_score
from cardinality_detector.analysis.unused import detect_unused_metrics
from cardinality_detector.cli.callbacks import load_config, make_backend_config
from cardinality_detector.models.analysis import AnalysisResult, Recommendation, Severity
from cardinality_detector.output import FORMATTERS

console = Console()


async def _run_analysis(
    backend: str,
    url: str,
    tenant_id: Optional[str],
    timeout: float,
    config_path: Optional[Path],
    output_format: str,
    output_file: Optional[Path],
) -> None:
    """Run the full analysis pipeline."""
    config = load_config(config_path)
    backend_config = make_backend_config(backend, url, tenant_id, timeout)
    adapter = get_adapter(backend_config)

    async with adapter:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            # Step 1: Get metric names
            names_task = progress.add_task("Fetching metric names...", total=None)
            try:
                metric_names = await adapter.get_metric_names()
            except TSDBError as exc:
                console.print(f"[red]Failed to fetch metric names: {exc}[/red]")
                raise typer.Exit(1)
            progress.update(names_task, completed=1, total=1)
            console.print(f"Found [cyan]{len(metric_names):,}[/cyan] metrics")

            # Step 2: Run analysis in parallel
            card_task = progress.add_task("Detecting cardinality exploders...", total=None)
            unused_task = progress.add_task("Detecting unused metrics...", total=None)

            exploders, unused = await asyncio.gather(
                detect_exploders(adapter, config.thresholds, progress, card_task),
                detect_unused_metrics(
                    adapter, config.thresholds, metric_names, progress, unused_task
                ),
            )

            # Step 3: Coverage and growth
            coverage_task = progress.add_task("Analyzing coverage...", total=None)
            coverage = await analyze_coverage(adapter, config.thresholds, metric_names)
            progress.update(coverage_task, completed=1, total=1)

            growth_task = progress.add_task("Analyzing growth...", total=None)
            growth = await analyze_growth(adapter, config.thresholds, exploders)
            progress.update(growth_task, completed=1, total=1)

        # Build result
        result = AnalysisResult(
            backend_name=backend_config.name,
            backend_type=backend_config.type.value,
            backend_url=backend_config.url,
            total_metrics=len(metric_names),
            total_series=growth.total_series_now,
            exploders=exploders,
            unused_metrics=unused,
            coverage=coverage,
            growth=growth,
        )

        # Generate recommendations
        result.recommendations = _generate_recommendations(result)

        # Compute health score
        result.health_score = compute_health_score(result, config.thresholds)

        # Format output
        formatter = FORMATTERS.get(output_format)
        if not formatter:
            console.print(f"[red]Unknown format: {output_format}[/red]")
            raise typer.Exit(1)

        output = formatter(result)

        if output_file:
            output_file.write_text(output)
            console.print(f"Report written to [cyan]{output_file}[/cyan]")
        else:
            console.print()
            console.print(output)


def _generate_recommendations(result: AnalysisResult) -> list[Recommendation]:
    """Generate actionable recommendations from the analysis."""
    recs: list[Recommendation] = []

    for exp in result.exploders[:5]:
        recs.append(
            Recommendation(
                severity=Severity.CRITICAL if exp.metric.series_count > 50000 else Severity.WARNING,
                title=f"Reduce cardinality of {exp.metric.name}",
                description=exp.recommendation,
                metric_name=exp.metric.name,
                estimated_series_savings=int(exp.metric.series_count * 0.5),
            )
        )

    if len(result.unused_metrics) > 10:
        recs.append(
            Recommendation(
                severity=Severity.WARNING,
                title="Drop unused metrics",
                description=(
                    f"{len(result.unused_metrics)} metrics appear unused. "
                    f"Consider adding metric_relabel_configs to drop them at ingestion."
                ),
                estimated_series_savings=len(result.unused_metrics) * 10,
            )
        )

    if result.coverage.red_coverage_pct < 100:
        recs.append(
            Recommendation(
                severity=Severity.INFO,
                title="Improve RED method coverage",
                description=(
                    f"RED method coverage is {result.coverage.red_coverage_pct:.0f}%. "
                    f"Ensure rate, error, and duration metrics are instrumented for all services."
                ),
            )
        )

    if not result.coverage.has_recording_rules:
        recs.append(
            Recommendation(
                severity=Severity.INFO,
                title="Consider adding recording rules",
                description=(
                    "No recording rules detected. Recording rules pre-aggregate data "
                    "and reduce query-time cardinality impact."
                ),
            )
        )

    return recs


def analyze_command(
    backend: str = typer.Option("prometheus", help="Backend type"),
    url: str = typer.Option(..., help="Backend URL (e.g. http://localhost:9090)"),
    tenant_id: Optional[str] = typer.Option(None, "--tenant-id", help="Tenant ID for multi-tenant backends"),
    timeout: float = typer.Option(30.0, help="Request timeout in seconds"),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Config file path"),
    output_format: str = typer.Option("markdown", "--format", "-f", help="Output format: json, markdown, html, prometheus"),
    output_file: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file path"),
) -> None:
    """Run cardinality analysis on a TSDB backend."""
    asyncio.run(_run_analysis(backend, url, tenant_id, timeout, config, output_format, output_file))
