"""Cortex adapter."""

from __future__ import annotations

from cardinality_detector.adapters.prometheus import PrometheusAdapter


class CortexAdapter(PrometheusAdapter):
    """Adapter for Cortex with tenant header support."""

    def _default_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.config.tenant_id:
            headers["X-Scope-OrgID"] = self.config.tenant_id
        return headers
