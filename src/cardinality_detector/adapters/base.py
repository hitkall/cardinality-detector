"""Abstract base class for TSDB adapters."""

from __future__ import annotations

import abc
from typing import Any, Optional

import httpx

from cardinality_detector.models.config import BackendConfig


class TSDBError(Exception):
    """Base exception for TSDB operations."""


class TSDBConnectionError(TSDBError):
    """Connection to TSDB failed."""


class TSDBQueryError(TSDBError):
    """A query to the TSDB failed."""


class TSDBAdapter(abc.ABC):
    """Abstract base for all TSDB backend adapters."""

    def __init__(self, config: BackendConfig) -> None:
        self.config = config
        self._client: Optional[httpx.AsyncClient] = None

    def _api_prefix(self) -> str:
        """URL path prefix for the API (e.g. /api/v1)."""
        return "/api/v1"

    def _default_headers(self) -> dict[str, str]:
        """Default headers sent with every request."""
        return {}

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {**self._default_headers(), **self.config.headers}
            self._client = httpx.AsyncClient(
                base_url=self.config.url.rstrip("/"),
                headers=headers,
                timeout=self.config.timeout,
                verify=not self.config.tls_skip_verify,
            )
        return self._client

    async def _get(self, path: str, params: Optional[dict[str, Any]] = None) -> Any:
        """Make a GET request and return the parsed JSON 'data' field."""
        client = await self._get_client()
        url = f"{self._api_prefix()}{path}"
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
        except httpx.ConnectError as exc:
            raise TSDBConnectionError(
                f"Cannot connect to {self.config.name} at {self.config.url}: {exc}"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise TSDBQueryError(
                f"HTTP {exc.response.status_code} from {self.config.name}: {exc.response.text[:200]}"
            ) from exc
        except httpx.HTTPError as exc:
            raise TSDBError(f"HTTP error from {self.config.name}: {exc}") from exc

        body = resp.json()
        if body.get("status") == "error":
            raise TSDBQueryError(
                f"API error from {self.config.name}: {body.get('error', 'unknown')}"
            )
        return body.get("data", body)

    async def _post(self, path: str, data: Optional[dict[str, Any]] = None) -> Any:
        """Make a POST request and return the parsed JSON 'data' field."""
        client = await self._get_client()
        url = f"{self._api_prefix()}{path}"
        try:
            resp = await client.post(url, data=data)
            resp.raise_for_status()
        except httpx.ConnectError as exc:
            raise TSDBConnectionError(
                f"Cannot connect to {self.config.name} at {self.config.url}: {exc}"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise TSDBQueryError(
                f"HTTP {exc.response.status_code} from {self.config.name}: {exc.response.text[:200]}"
            ) from exc
        except httpx.HTTPError as exc:
            raise TSDBError(f"HTTP error from {self.config.name}: {exc}") from exc

        body = resp.json()
        if body.get("status") == "error":
            raise TSDBQueryError(
                f"API error from {self.config.name}: {body.get('error', 'unknown')}"
            )
        return body.get("data", body)

    @abc.abstractmethod
    async def get_metric_names(self) -> list[str]:
        """Return all metric names."""

    @abc.abstractmethod
    async def get_series_count(self, metric_name: str) -> int:
        """Return the number of active series for a metric."""

    @abc.abstractmethod
    async def get_label_values(self, label_name: str, metric_name: Optional[str] = None) -> list[str]:
        """Return distinct values for a label, optionally scoped to a metric."""

    @abc.abstractmethod
    async def get_tsdb_status(self) -> dict[str, Any]:
        """Return TSDB status information."""

    @abc.abstractmethod
    async def get_metric_metadata(self) -> dict[str, Any]:
        """Return metric metadata (type, help)."""

    @abc.abstractmethod
    async def query_range(
        self, query: str, start: str, end: str, step: str
    ) -> list[dict[str, Any]]:
        """Execute a range query and return the result."""

    @abc.abstractmethod
    async def query_instant(self, query: str) -> list[dict[str, Any]]:
        """Execute an instant query and return the result."""

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def __aenter__(self) -> "TSDBAdapter":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()
