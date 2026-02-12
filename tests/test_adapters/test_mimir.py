"""Tests for Mimir adapter."""

from __future__ import annotations

import httpx
import pytest
import respx

from cardinality_detector.adapters.mimir import MimirAdapter
from cardinality_detector.models.config import BackendConfig, BackendType


@pytest.fixture
def adapter() -> MimirAdapter:
    config = BackendConfig(
        name="test-mimir",
        type=BackendType.MIMIR,
        url="http://mimir:8080",
        tenant_id="test-tenant",
        timeout=5.0,
    )
    return MimirAdapter(config)


def test_api_prefix(adapter: MimirAdapter) -> None:
    assert adapter._api_prefix() == "/prometheus/api/v1"


def test_default_headers(adapter: MimirAdapter) -> None:
    headers = adapter._default_headers()
    assert headers["X-Scope-OrgID"] == "test-tenant"


def test_default_headers_no_tenant() -> None:
    config = BackendConfig(
        name="test", type=BackendType.MIMIR, url="http://mimir:8080", timeout=5.0
    )
    adapter = MimirAdapter(config)
    assert adapter._default_headers() == {}


@respx.mock
@pytest.mark.asyncio
async def test_get_metric_names_uses_correct_prefix(adapter: MimirAdapter) -> None:
    route = respx.get("http://mimir:8080/prometheus/api/v1/label/__name__/values").mock(
        return_value=httpx.Response(200, json={"status": "success", "data": ["up"]})
    )
    names = await adapter.get_metric_names()
    assert names == ["up"]
    assert route.called
    await adapter.close()
