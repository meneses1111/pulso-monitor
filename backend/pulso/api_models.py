from datetime import datetime

from pydantic import BaseModel

from pulso.probes import ErrorKind, Status


class Check(BaseModel):
    checked_at: datetime
    ok: bool
    latency_ms: int
    http_status: int | None
    error_kind: ErrorKind | None


class Service(BaseModel):
    id: str
    name: str
    status: Status
    consecutive_failures: int
    last_checked_at: datetime | None
    last_latency_ms: int | None
    last_http_status: int | None
    recent: list[bool]


class Metrics(BaseModel):
    samples: int
    uptime: float | None
    p95_ms: int | None


class Incident(BaseModel):
    id: int
    service_id: str
    service_name: str
    opened_at: datetime
    closed_at: datetime | None


class DemoState(BaseModel):
    online: bool


class Dashboard(BaseModel):
    observed_at: datetime
    interval_seconds: int
    failure_threshold: int
    services: list[Service]
    metrics: Metrics
    incidents: list[Incident]
    demo: DemoState | None
