import asyncio
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from typing import Annotated

import httpx
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from pulso.api_models import Check, Dashboard, DemoState, Incident, Metrics, Service
from pulso.config import Settings
from pulso.probes import monitor_loop
from pulso.repository import Repository, migrate


def create_app(settings: Settings | None = None, *, run_checks: bool = True) -> FastAPI:
    settings = settings or Settings.from_environment()
    schedule = settings.schedule
    targets = settings.targets
    ids = [target.id for target in targets]

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        pool = AsyncConnectionPool(
            settings.dsn, kwargs={"row_factory": dict_row}, min_size=1, max_size=4, open=False
        )
        async with (
            pool,
            httpx.AsyncClient(trust_env=False, timeout=schedule.timeout_seconds) as client,
        ):
            await pool.wait(timeout=10)
            await migrate(pool)
            repository = Repository(pool)
            await repository.register(targets)
            app.state.repository = repository
            app.state.demo_online = True
            task = None
            if run_checks and targets:
                task = asyncio.create_task(
                    monitor_loop(
                        client,
                        repository,
                        targets,
                        schedule.interval_seconds,
                        schedule.timeout_seconds,
                        schedule.failure_threshold,
                    )
                )
            try:
                yield
            finally:
                if task is not None:
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task

    app = FastAPI(title="Pulso Monitor", version="0.1.0", lifespan=lifespan)

    @app.get("/api/health")
    async def health():
        async with app.state.repository.pool.connection() as conn:
            await conn.execute("SELECT 1")
        return {"status": "ok"}

    @app.get("/api/dashboard", response_model=Dashboard)
    async def dashboard(response: Response):
        response.headers["Cache-Control"] = "no-store"
        services, metrics, incidents = await app.state.repository.dashboard(ids)
        demo = DemoState(online=app.state.demo_online) if settings.demo_port is not None else None
        return Dashboard(
            observed_at=datetime.now(UTC),
            interval_seconds=schedule.interval_seconds,
            failure_threshold=schedule.failure_threshold,
            services=[Service(**row) for row in services],
            metrics=Metrics(**metrics),
            incidents=[Incident(**row) for row in incidents],
            demo=demo,
        )

    @app.get("/api/services/{service_id}/checks", response_model=list[Check])
    async def history(
        service_id: str, response: Response, limit: Annotated[int, Query(ge=1, le=120)] = 60
    ):
        if service_id not in ids:
            raise HTTPException(status_code=404, detail="Servicio no encontrado")
        response.headers["Cache-Control"] = "no-store"
        return await app.state.repository.history(service_id, limit)

    if settings.demo_port is not None:

        @app.post("/api/demo", response_model=DemoState)
        async def update_demo(state: DemoState):
            app.state.demo_online = state.online
            return state

        @app.get("/_demo/probe", include_in_schema=False)
        async def demo_probe():
            return Response(status_code=200 if app.state.demo_online else 503)

    if (settings.web_dir / "index.html").is_file():
        app.mount("/", StaticFiles(directory=settings.web_dir, html=True), name="panel")

    return app
