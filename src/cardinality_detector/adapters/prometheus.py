"""Prometheus adapter."""

from __future__ import annotations

from typing import Any, Optional

from cardinality_detector.adapters.base import TSDBAdapter


class PrometheusAdapter(TSDBAdapter):
    """Adapter for vanilla Prometheus."""

    async def get_metric_names(self) -> list[str]:
        data = await self._get("/label/__name__/values")
        return sorted(data) if isinstance(data, list) else []

    async def get_series_count(self, metric_name: str) -> int:
        data = await self._get("/series", params={"match[]": metric_name})
        return len(data) if isinstance(data, list) else 0

    async def get_label_values(
        self, label_name: str, metric_name: Optional[str] = None
    ) -> list[str]:
        params: dict[str, str] = {}
        if metric_name:
            params["match[]"] = metric_name
        data = await self._get(f"/label/{label_name}/values", params=params or None)
        return sorted(data) if isinstance(data, list) else []

    async def get_tsdb_status(self) -> dict[str, Any]:
        return await self._get("/status/tsdb")

    async def get_metric_metadata(self) -> dict[str, Any]:
        return await self._get("/targets/metadata")

    async def query_range(
        self, query: str, start: str, end: str, step: str
    ) -> list[dict[str, Any]]:
        data = await self._get(
            "/query_range",
            params={"query": query, "start": start, "end": end, "step": step},
        )
        if isinstance(data, dict):
            return data.get("result", [])
        return []

    async def query_instant(self, query: str) -> list[dict[str, Any]]:
        data = await self._get("/query", params={"query": query})
        if isinstance(data, dict):
            return data.get("result", [])
        return []
