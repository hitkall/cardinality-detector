"""Watch command - continuous monitoring with delta reporting."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from cardinality_detector.adapters.registry import get_adapter
from cardinality_detector.analysis.cardinality import detect_exploders
from cardinality_detector.analysis.coverage import analyze_coverage
from cardinality_detector.analysis.growth import analyze_growth
from cardinality_detector.analysis.scorer import compute_health_score
from cardinality_detector.analysis.unused import detect_unused_metrics
from cardinality_detector.cli.callbacks import load_config, make_backend_config
from cardinality_detector.models.analysis import AnalysisResult

console = Console()


async def _run_watch(
    backend: str,
    url: str,
    tenant_id: Optional[str],
    timeout: float,
    config_path: Optional[Path],
    interval: int,
) -> None:
    """Run analysis in a loop, reporting deltas."""
    config = load_config(config_path)
    backend_config = make_backend_config(backend, url, tenant_id, timeout)
    previous: Optional[AnalysisResult] = None

    console.print(
        f"[cyan]Watching {backend_config.name} every {interval}s. Press Ctrl+C to stop.[/cyan]"
    )

    while True:
        adapter = get_adapter(backend_config)
        try:
            async with adapter:
                metric_names = await adapter.get_metric_names()
                exploders, unused = await asyncio.gather(
                    detect_exploders(adapter, config.thresholds),
                    detect_unused_metrics(adapter, config.thresholds, metric_names),
                )
                coverage = await analyze_coverage(adapter, config.thresholds, metric_names)
                growth = await analyze_growth(adapter, config.thresholds, exploders)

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
                result.health_score = compute_health_score(result, config.thresholds)

                _print_delta(result, previous)
                previous = result

        except Exception as exc:
            console.print(f"[red]Error during analysis: {exc}[/red]")

        await asyncio.sleep(interval)


def _print_delta(current: AnalysisResult, previous: Optional[AnalysisResult]) -> None:
    """Print a summary with deltas from the previous run."""
    now = datetime.utcnow().strftime("%H:%M:%S")
    table = Table(title=f"[{now}] {current.backend_name}")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_column("Delta", justify="right")

    def delta(curr: int | float, prev: Optional[int | float]) -> str:
        if prev is None:
            return ""
        d = curr - prev
        if isinstance(d, float):
            return f"{d:+.1f}"
        return f"{d:+d}"

    table.add_row(
        "Health Score",
        f"{current.health_score.score:.0f}",
        delta(current.health_score.score, previous.health_score.score if previous else None),
    )
    table.add_row(
        "Total Series",
        f"{current.total_series:,}",
        delta(current.total_series, previous.total_series if previous else None),
    )
    table.add_row(
        "Exploders",
        str(len(current.exploders)),
        delta(len(current.exploders), len(previous.exploders) if previous else None),
    )
    table.add_row(
        "Unused",
        str(len(current.unused_metrics)),
        delta(len(current.unused_metrics), len(previous.unused_metrics) if previous else None),
    )

    console.print(table)


def watch_command(
    backend: str = typer.Option("prometheus", help="Backend type"),
    url: str = typer.Option(..., help="Backend URL"),
    tenant_id: Optional[str] = typer.Option(None, "--tenant-id", help="Tenant ID"),
    timeout: float = typer.Option(30.0, help="Request timeout in seconds"),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Config file path"),
    interval: int = typer.Option(300, "--interval", "-i", help="Seconds between analysis runs"),
) -> None:
    """Continuously monitor a TSDB backend with delta reporting."""
    try:
        asyncio.run(_run_watch(backend, url, tenant_id, timeout, config, interval))
    except KeyboardInterrupt:
        console.print("\n[yellow]Watch stopped.[/yellow]")
