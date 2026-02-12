"""Tests for Prometheus adapter."""

from __future__ import annotations

import httpx
import pytest
import respx

from cardinality_detector.adapters.prometheus import PrometheusAdapter
from cardinality_detector.adapters.base import TSDBConnectionError, TSDBQueryError
from cardinality_detector.models.config import BackendConfig, BackendType


@pytest.fixture
def config() -> BackendConfig:
    return BackendConfig(
        name="test", type=BackendType.PROMETHEUS, url="http://prom:9090", timeout=5.0
    )


@pytest.fixture
def adapter(config: BackendConfig) -> PrometheusAdapter:
    return PrometheusAdapter(config)


@respx.mock
@pytest.mark.asyncio
async def test_get_metric_names(adapter: PrometheusAdapter) -> None:
    respx.get("http://prom:9090/api/v1/label/__name__/values").mock(
        return_value=httpx.Response(
            200, json={"status": "success", "data": ["up", "http_requests_total", "go_gc_duration_seconds"]}
        )
    )
    names = await adapter.get_metric_names()
    assert names == ["go_gc_duration_seconds", "http_requests_total", "up"]
    await adapter.close()


@respx.mock
@pytest.mark.asyncio
async def test_get_series_count(adapter: PrometheusAdapter) -> None:
    respx.get("http://prom:9090/api/v1/series").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "success",
                "data": [
                    {"__name__": "up", "job": "a"},
                    {"__name__": "up", "job": "b"},
                ],
            },
        )
    )
    count = await adapter.get_series_count("up")
    assert count == 2
    await adapter.close()


@respx.mock
@pytest.mark.asyncio
async def test_get_label_values(adapter: PrometheusAdapter) -> None:
    respx.get("http://prom:9090/api/v1/label/job/values").mock(
        return_value=httpx.Response(200, json={"status": "success", "data": ["prometheus", "node"]})
    )
    values = await adapter.get_label_values("job")
    assert values == ["node", "prometheus"]
    await adapter.close()


@respx.mock
@pytest.mark.asyncio
async def test_get_tsdb_status(adapter: PrometheusAdapter) -> None:
    respx.get("http://prom:9090/api/v1/status/tsdb").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "success",
                "data": {
                    "headStats": {"numSeries": 5000, "numLabelPairs": 200},
                    "seriesCountByMetricName": [{"name": "up", "value": 10}],
                },
            },
        )
    )
    status = await adapter.get_tsdb_status()
    assert status["headStats"]["numSeries"] == 5000
    await adapter.close()


@respx.mock
@pytest.mark.asyncio
async def test_query_instant(adapter: PrometheusAdapter) -> None:
    respx.get("http://prom:9090/api/v1/query").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "success",
                "data": {
                    "resultType": "vector",
                    "result": [{"metric": {"__name__": "up"}, "value": [1234, "1"]}],
                },
            },
        )
    )
    result = await adapter.query_instant("up")
    assert len(result) == 1
    assert result[0]["metric"]["__name__"] == "up"
    await adapter.close()


@respx.mock
@pytest.mark.asyncio
async def test_query_range(adapter: PrometheusAdapter) -> None:
    respx.get("http://prom:9090/api/v1/query_range").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "success",
                "data": {
                    "resultType": "matrix",
                    "result": [
                        {
                            "metric": {"__name__": "up"},
                            "values": [[1234, "1"], [1235, "1"]],
                        }
                    ],
                },
            },
        )
    )
    result = await adapter.query_range("up", "1234", "1235", "1")
    assert len(result) == 1
    await adapter.close()


@respx.mock
@pytest.mark.asyncio
async def test_api_error_raises(adapter: PrometheusAdapter) -> None:
    respx.get("http://prom:9090/api/v1/label/__name__/values").mock(
        return_value=httpx.Response(
            200, json={"status": "error", "error": "bad query"}
        )
    )
    with pytest.raises(TSDBQueryError, match="bad query"):
        await adapter.get_metric_names()
    await adapter.close()


@respx.mock
@pytest.mark.asyncio
async def test_http_error_raises(adapter: PrometheusAdapter) -> None:
    respx.get("http://prom:9090/api/v1/label/__name__/values").mock(
        return_value=httpx.Response(500, text="Internal Server Error")
    )
    with pytest.raises(TSDBQueryError, match="500"):
        await adapter.get_metric_names()
    await adapter.close()
