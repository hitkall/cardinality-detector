"""Grafana Mimir adapter."""

from __future__ import annotations

from typing import Any, Optional

from cardinality_detector.adapters.prometheus import PrometheusAdapter


class MimirAdapter(PrometheusAdapter):
    """Adapter for Grafana Mimir with tenant support and cardinality endpoints."""

    def _api_prefix(self) -> str:
        return "/prometheus/api/v1"

    def _default_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.config.tenant_id:
            headers["X-Scope-OrgID"] = self.config.tenant_id
        return headers

    async def get_label_names_cardinality(
        self, selector: Optional[str] = None, limit: int = 20
    ) -> list[dict[str, Any]]:
        """Use Mimir's /cardinality/label_names endpoint."""
        params: dict[str, Any] = {"limit": limit}
        if selector:
            params["selector"] = selector
        return await self._get("/cardinality/label_names", params=params)

    async def get_label_values_cardinality(
        self, label_names: list[str], selector: Optional[str] = None, limit: int = 20
    ) -> list[dict[str, Any]]:
        """Use Mimir's /cardinality/label_values endpoint."""
        params: dict[str, Any] = {"label_names[]": label_names, "limit": limit}
        if selector:
            params["selector"] = selector
        return await self._get("/cardinality/label_values", params=params)

    async def get_active_series(self, selector: Optional[str] = None) -> int:
        """Use Mimir's /cardinality/active_series endpoint."""
        params: dict[str, Any] = {}
        if selector:
            params["selector"] = selector
        data = await self._get("/cardinality/active_series", params=params)
        if isinstance(data, dict):
            return data.get("data", [{}])[0].get("active_count", 0) if data.get("data") else 0
        return 0
