"""Config command - generate example configuration."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

console = Console()

EXAMPLE_CONFIG = """\
# Cardinality Detector Configuration
# See: https://github.com/your-org/cardinality-detector

backends:
  - name: production-prometheus
    type: prometheus
    url: http://localhost:9090
    timeout: 30.0
    concurrency: 10

  # - name: production-mimir
  #   type: mimir
  #   url: http://mimir.example.com
  #   tenant_id: my-tenant
  #   timeout: 30.0
  #   concurrency: 10

  # - name: production-thanos
  #   type: thanos
  #   url: http://thanos-query.example.com
  #   timeout: 60.0
  #   concurrency: 5

  # - name: production-vm
  #   type: victoriametrics
  #   url: http://victoriametrics.example.com
  #   timeout: 30.0
  #   concurrency: 10

  # - name: production-cortex
  #   type: cortex
  #   url: http://cortex.example.com
  #   tenant_id: my-tenant
  #   timeout: 30.0

thresholds:
  exploder_series_count: 10000
  exploder_growth_rate: 0.1
  unused_query_days: 30
  high_cardinality_label: 1000
  warning_total_series: 1000000
  critical_total_series: 5000000

default_output_format: markdown
watch_interval_seconds: 300
"""

config_app = typer.Typer(help="Configuration management commands.")


@config_app.command("init")
def config_init(
    output: Path = typer.Option(
        Path("cardinality-detector.yaml"),
        "--output", "-o",
        help="Output path for the config file",
    ),
    force: bool = typer.Option(False, "--force", help="Overwrite existing file"),
) -> None:
    """Generate an example configuration file."""
    if output.exists() and not force:
        console.print(
            f"[yellow]File already exists: {output}. Use --force to overwrite.[/yellow]"
        )
        raise typer.Exit(1)

    output.write_text(EXAMPLE_CONFIG)
    console.print(f"Config written to [cyan]{output}[/cyan]")
