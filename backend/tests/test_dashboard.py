import asyncio
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pulso.config import Schedule, Settings, Target
from pulso.main import create_app
from pulso.probes import Sample


@pytest.fixture
def monitor(tmp_path):
    dsn = os.getenv("PULSO_TEST_DSN")
    if not dsn:
        pytest.skip("Define PULSO_TEST_DSN para verificar con PostgreSQL")
    name = f"fixture-{uuid4().hex}"
    target = Target(id=name, name="Servicio de prueba", url="http://127.0.0.1:9/health")
    app = create_app(Settings(dsn, Schedule(targets=[target]), web_dir=tmp_path), run_checks=False)
    with TestClient(app, backend_options={"loop_factory": asyncio.SelectorEventLoop}) as client:
        yield client, app.state.repository, name


def test_persists_one_incident_until_recovery(monitor):
    client, repository, service_id = monitor
    now = datetime.now(UTC) - timedelta(minutes=1)

    def record(offset, status, latency):
        at = now + timedelta(seconds=offset)
        error = None if status == 200 else "http"
        client.portal.call(repository.record, service_id, Sample(at, latency, status, error), 2)

    def dashboard():
        result = client.get("/api/dashboard")
        assert result.status_code == 200
        return result.json()

    record(0, 200, 10)
    record(5, 503, 20)
    assert dashboard()["services"][0]["status"] == "online"
    assert dashboard()["incidents"] == []

    record(10, 503, 30)
    record(15, 503, 40)
    outage = dashboard()
    assert outage["services"][0]["status"] == "offline"
    assert len(outage["incidents"]) == 1
    assert outage["incidents"][0]["closed_at"] is None

    record(20, 200, 110)
    record(15, 503, 40)
    recovered = dashboard()
    assert recovered["services"][0]["status"] == "online"
    assert recovered["services"][0]["recent"] == [True, False, False, False, True]
    assert recovered["metrics"] == {"samples": 5, "uptime": 40.0, "p95_ms": 105}
    assert recovered["incidents"][0]["id"] == outage["incidents"][0]["id"]
    assert recovered["incidents"][0]["closed_at"] is not None

    checks = client.get(f"/api/services/{service_id}/checks", params={"limit": 2}).json()
    assert [result["ok"] for result in checks] == [False, True]
    assert client.get("/api/services/does-not-exist/checks").status_code == 404


def test_empty_dashboard_and_demo_route_is_disabled(monitor):
    client, _, _ = monitor
    response = client.get("/api/dashboard")
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["metrics"] == {"samples": 0, "uptime": None, "p95_ms": None}
    assert response.json()["demo"] is None
    assert client.post("/api/demo", json={"online": False}).status_code == 404
