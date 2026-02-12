"""Shared CLI callbacks and config loading."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml
from rich.console import Console

from cardinality_detector.models.config import AppConfig, BackendConfig, BackendType

console = Console()

CONFIG_SEARCH_PATHS = [
    Path("cardinality-detector.yaml"),
    Path("cardinality-detector.yml"),
    Path.home() / ".config" / "cardinality-detector" / "config.yaml",
    Path.home() / ".config" / "cardinality-detector" / "config.yml",
]


def load_config(config_path: Optional[Path] = None) -> AppConfig:
    """Load config from file, searching default paths if none specified."""
    if config_path:
        return _load_config_file(config_path)

    for path in CONFIG_SEARCH_PATHS:
        if path.exists():
            return _load_config_file(path)

    return AppConfig()


def _load_config_file(path: Path) -> AppConfig:
    """Load and parse a config file."""
    try:
        with open(path) as f:
            data = yaml.safe_load(f) or {}
        return AppConfig.model_validate(data)
    except Exception as exc:
        console.print(f"[red]Error loading config from {path}: {exc}[/red]")
        raise SystemExit(1)


def make_backend_config(
    backend: str,
    url: str,
    tenant_id: Optional[str] = None,
    timeout: float = 30.0,
) -> BackendConfig:
    """Create a BackendConfig from CLI flags."""
    return BackendConfig(
        name=f"{backend}@{url}",
        type=BackendType(backend),
        url=url,
        tenant_id=tenant_id,
        timeout=timeout,
    )
