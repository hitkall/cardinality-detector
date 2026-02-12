"""VictoriaMetrics adapter."""

from __future__ import annotations

from typing import Any

from cardinality_detector.adapters.prometheus import PrometheusAdapter


class VictoriaMetricsAdapter(PrometheusAdapter):
    """Adapter for VictoriaMetrics with native status endpoints."""

    async def get_tsdb_status(self) -> dict[str, Any]:
        """Use VM-native /api/v1/status/tsdb with extended data."""
        data = await self._get("/status/tsdb")
        return data if isinstance(data, dict) else {}

    async def get_top_queries(self, top_n: int = 20) -> dict[str, Any]:
        """Return top queries by frequency and duration."""
        client = await self._get_client()
        resp = await client.get(
            "/api/v1/status/top_queries", params={"topN": top_n}
        )
        resp.raise_for_status()
        body = resp.json()
        return body.get("data", body)

    async def get_active_queries(self) -> list[dict[str, Any]]:
        """Return currently active queries."""
        client = await self._get_client()
        resp = await client.get("/api/v1/status/active_queries")
        resp.raise_for_status()
        body = resp.json()
        return body.get("data", [])

    async def get_series_count(self, metric_name: str) -> int:
        """Use VM's series counting which is more efficient."""
        data = await self._get("/series/count")
        if isinstance(data, dict):
            # VM returns total; fall back to match-based for per-metric
            pass
        return await super().get_series_count(metric_name)
