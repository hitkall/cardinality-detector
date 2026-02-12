"""Compare command - diff analysis between two backends."""

from __future__ import annotations

import asyncio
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


async def _analyze_single(
    backend: str, url: str, tenant_id: Optional[str], timeout: float, config_path: Optional[Path]
) -> AnalysisResult:
    """Run analysis on a single backend."""
    config = load_config(config_path)
    backend_config = make_backend_config(backend, url, tenant_id, timeout)
    adapter = get_adapter(backend_config)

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
        return result


async def _run_compare(
    backend_a: str, url_a: str, tenant_a: Optional[str],
    backend_b: str, url_b: str, tenant_b: Optional[str],
    timeout: float, config_path: Optional[Path],
) -> None:
    """Run analysis on two backends and compare."""
    console.print("[cyan]Analyzing both backends...[/cyan]")

    result_a, result_b = await asyncio.gather(
        _analyze_single(backend_a, url_a, tenant_a, timeout, config_path),
        _analyze_single(backend_b, url_b, tenant_b, timeout, config_path),
    )

    # Comparison table
    table = Table(title="Backend Comparison")
    table.add_column("Metric", style="bold")
    table.add_column(result_a.backend_name, justify="right")
    table.add_column(result_b.backend_name, justify="right")
    table.add_column("Delta", justify="right")

    rows = [
        ("Health Score", f"{result_a.health_score.score:.0f}", f"{result_b.health_score.score:.0f}",
         f"{result_b.health_score.score - result_a.health_score.score:+.0f}"),
        ("Grade", result_a.health_score.grade.value, result_b.health_score.grade.value, ""),
        ("Total Metrics", f"{result_a.total_metrics:,}", f"{result_b.total_metrics:,}",
         f"{result_b.total_metrics - result_a.total_metrics:+,}"),
        ("Total Series", f"{result_a.total_series:,}", f"{result_b.total_series:,}",
         f"{result_b.total_series - result_a.total_series:+,}"),
        ("Exploders", str(len(result_a.exploders)), str(len(result_b.exploders)),
         f"{len(result_b.exploders) - len(result_a.exploders):+d}"),
        ("Unused Metrics", str(len(result_a.unused_metrics)), str(len(result_b.unused_metrics)),
         f"{len(result_b.unused_metrics) - len(result_a.unused_metrics):+d}"),
        ("RED Coverage", f"{result_a.coverage.red_coverage_pct:.0f}%",
         f"{result_b.coverage.red_coverage_pct:.0f}%", ""),
        ("USE Coverage", f"{result_a.coverage.use_coverage_pct:.0f}%",
         f"{result_b.coverage.use_coverage_pct:.0f}%", ""),
    ]

    for row in rows:
        table.add_row(*row)

    console.print(table)

    # Metric coverage diff
    metrics_a = {m for m in [e.metric.name for e in result_a.exploders]}
    metrics_b = {m for m in [e.metric.name for e in result_b.exploders]}
    only_a = metrics_a - metrics_b
    only_b = metrics_b - metrics_a

    if only_a:
        console.print(f"\n[yellow]Exploders only in {result_a.backend_name}:[/yellow]")
        for name in sorted(only_a):
            console.print(f"  - {name}")

    if only_b:
        console.print(f"\n[yellow]Exploders only in {result_b.backend_name}:[/yellow]")
        for name in sorted(only_b):
            console.print(f"  - {name}")


def compare_command(
    backend_a: str = typer.Option(..., "--backend-a", help="First backend type"),
    url_a: str = typer.Option(..., "--url-a", help="First backend URL"),
    tenant_a: Optional[str] = typer.Option(None, "--tenant-a", help="First backend tenant ID"),
    backend_b: str = typer.Option(..., "--backend-b", help="Second backend type"),
    url_b: str = typer.Option(..., "--url-b", help="Second backend URL"),
    tenant_b: Optional[str] = typer.Option(None, "--tenant-b", help="Second backend tenant ID"),
    timeout: float = typer.Option(30.0, help="Request timeout in seconds"),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Config file path"),
) -> None:
    """Compare cardinality analysis between two TSDB backends."""
    asyncio.run(_run_compare(backend_a, url_a, tenant_a, backend_b, url_b, tenant_b, timeout, config))
