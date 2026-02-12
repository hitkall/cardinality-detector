"""Thanos adapter."""

from __future__ import annotations

from typing import Any, Optional

from cardinality_detector.adapters.prometheus import PrometheusAdapter


class ThanosAdapter(PrometheusAdapter):
    """Adapter for Thanos with dedup and partial_response support."""

    def _extra_params(self) -> dict[str, str]:
        return {"dedup": "true", "partial_response": "true"}

    async def _get(self, path: str, params: Optional[dict[str, Any]] = None) -> Any:
        merged = {**self._extra_params(), **(params or {})}
        return await super()._get(path, params=merged)

    async def get_stores(self) -> list[dict[str, Any]]:
        """Return Thanos store status information."""
        client = await self._get_client()
        resp = await client.get("/api/v1/stores")
        resp.raise_for_status()
        body = resp.json()
        return body.get("data", {}).get("stores", [])
