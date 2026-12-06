import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

import httpx

from pulso.config import Target

logger = logging.getLogger(__name__)
Status = Literal["pending", "online", "offline"]
ErrorKind = Literal["timeout", "network", "http"]


@dataclass(frozen=True)
class Sample:
    checked_at: datetime
    latency_ms: int
    http_status: int | None
    error_kind: ErrorKind | None = None

    @property
    def ok(self) -> bool:
        return self.error_kind is None


def advance_status(status: Status, failures: int, ok: bool, threshold: int) -> tuple[Status, int]:
    if ok:
        return "online", 0
    failures = min(failures + 1, threshold)
    if failures >= threshold or status == "offline":
        return "offline", failures
    return status, failures


async def probe(client: httpx.AsyncClient, target: Target, timeout: float) -> Sample:
    start = time.monotonic()
    http_status = None
    error: ErrorKind | None = None
    try:
        async with asyncio.timeout(timeout):
            async with client.stream("GET", str(target.url), follow_redirects=False) as response:
                http_status = response.status_code
                if not response.is_success:
                    error = "http"
    except (TimeoutError, httpx.TimeoutException):
        error = "timeout"
    except httpx.RequestError:
        error = "network"
    return Sample(datetime.now(UTC), round((time.monotonic() - start) * 1000), http_status, error)


async def monitor_loop(client, repository, targets, interval, timeout, threshold):
    await asyncio.sleep(1)
    while True:
        started = time.monotonic()
        try:
            samples = await asyncio.gather(*(probe(client, target, timeout) for target in targets))
            for target, sample in zip(targets, samples, strict=True):
                await repository.record(target.id, sample, threshold)
        except Exception:
            logger.exception("No se pudo registrar el ciclo de monitoreo")
        await asyncio.sleep(max(0.1, interval - (time.monotonic() - started)))
