"""Tests for CLI app."""

from __future__ import annotations

from typer.testing import CliRunner

from cardinality_detector.cli.app import app

runner = CliRunner()


def test_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "cardinality" in result.output.lower()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_analyze_help() -> None:
    result = runner.invoke(app, ["analyze", "--help"])
    assert result.exit_code == 0
    assert "--backend" in result.output
    assert "--url" in result.output


def test_report_help() -> None:
    result = runner.invoke(app, ["report", "--help"])
    assert result.exit_code == 0
    assert "INPUT_FILE" in result.output


def test_compare_help() -> None:
    result = runner.invoke(app, ["compare", "--help"])
    assert result.exit_code == 0
    assert "--backend-a" in result.output
    assert "--backend-b" in result.output


def test_watch_help() -> None:
    result = runner.invoke(app, ["watch", "--help"])
    assert result.exit_code == 0
    assert "--interval" in result.output


def test_config_init_help() -> None:
    result = runner.invoke(app, ["config", "init", "--help"])
    assert result.exit_code == 0
    assert "--output" in result.output


def test_config_init(tmp_path) -> None:
    output = tmp_path / "test-config.yaml"
    result = runner.invoke(app, ["config", "init", "--output", str(output)])
    assert result.exit_code == 0
    assert output.exists()
    content = output.read_text()
    assert "backends:" in content
    assert "thresholds:" in content


def test_config_init_no_overwrite(tmp_path) -> None:
    output = tmp_path / "test-config.yaml"
    output.write_text("existing")
    result = runner.invoke(app, ["config", "init", "--output", str(output)])
    assert result.exit_code == 1


def test_config_init_force_overwrite(tmp_path) -> None:
    output = tmp_path / "test-config.yaml"
    output.write_text("existing")
    result = runner.invoke(app, ["config", "init", "--output", str(output), "--force"])
    assert result.exit_code == 0
    assert "backends:" in output.read_text()
