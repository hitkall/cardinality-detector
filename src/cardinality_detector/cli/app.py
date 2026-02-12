"""Main Typer application."""

from __future__ import annotations

import typer

from cardinality_detector import __version__
from cardinality_detector.cli.analyze import analyze_command
from cardinality_detector.cli.compare import compare_command
from cardinality_detector.cli.config_cmd import config_app
from cardinality_detector.cli.report import report_command
from cardinality_detector.cli.watch import watch_command

app = typer.Typer(
    name="cardinality-detector",
    help="Multi-TSDB cardinality exploder detector and health scorer.",
    no_args_is_help=True,
)


def version_callback(value: bool) -> None:
    if value:
        typer.echo(f"cardinality-detector {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False, "--version", "-v", callback=version_callback, is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    """Multi-TSDB cardinality exploder detector."""


app.command("analyze")(analyze_command)
app.command("report")(report_command)
app.command("compare")(compare_command)
app.command("watch")(watch_command)
app.add_typer(config_app, name="config")
