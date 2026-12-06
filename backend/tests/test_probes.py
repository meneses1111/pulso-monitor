import asyncio

import httpx
import pytest
from pulso.config import Schedule, Target
from pulso.probes import advance_status, probe

TARGET = Target(id="example", name="Ejemplo", url="https://example.test/health")


@pytest.mark.parametrize(
    ("status", "failures", "ok", "expected"),
    [
        ("pending", 0, False, ("pending", 1)),
        ("pending", 1, False, ("offline", 2)),
        ("online", 0, False, ("online", 1)),
        ("offline", 2, False, ("offline", 2)),
        ("offline", 2, True, ("online", 0)),
        ("online", 1, True, ("online", 0)),
    ],
)
def test_status_transitions(status, failures, ok, expected):
    assert advance_status(status, failures, ok, 2) == expected


@pytest.mark.parametrize("status,kind", [(200, None), (204, None), (302, "http"), (503, "http")])
def test_probe_records_status_without_following_redirects(status, kind):
    def handler(request):
        assert request.url.path == "/health"
        return httpx.Response(status, headers={"location": "/redirect"})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await probe(client, TARGET, 1)

    result = asyncio.run(run())
    assert result.http_status == status
    assert result.error_kind == kind
    assert result.latency_ms >= 0


def test_probe_sets_a_total_timeout():
    async def handler(_request):
        await asyncio.sleep(1)
        return httpx.Response(200)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await probe(client, TARGET, 0.01)

    result = asyncio.run(run())
    assert result.error_kind == "timeout"
    assert result.http_status is None


def test_schedule_rejects_duplicate_ids():
    with pytest.raises(ValueError, match="identificadores únicos"):
        Schedule(targets=[TARGET, TARGET])
