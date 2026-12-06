from pathlib import Path

from pulso.probes import Sample, advance_status

MIGRATIONS = Path(__file__).with_name("migrations")


async def migrate(pool):
    async with pool.connection() as conn:
        await conn.execute("SELECT pg_advisory_xact_lock(%s)", (0x50554C53,))
        await conn.execute("CREATE TABLE IF NOT EXISTS schema_migration (version TEXT PRIMARY KEY)")
        applied = await (await conn.execute("SELECT version FROM schema_migration")).fetchall()
        versions = {row["version"] for row in applied}
        for script in sorted(MIGRATIONS.glob("*.sql")):
            if script.name not in versions:
                await conn.execute(script.read_text(encoding="utf-8"), prepare=False)
                await conn.execute(
                    "INSERT INTO schema_migration (version) VALUES (%s)", (script.name,)
                )


class Repository:
    def __init__(self, pool):
        self.pool = pool

    async def register(self, targets):
        async with self.pool.connection() as conn, conn.cursor() as cursor:
            await cursor.executemany(
                "INSERT INTO service (id, name) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name",
                [(target.id, target.name) for target in targets],
            )

    async def record(self, service_id: str, sample: Sample, threshold: int):
        async with self.pool.connection() as conn:
            current = await (
                await conn.execute(
                    "SELECT status, consecutive_failures, last_checked_at FROM service WHERE id = %s FOR UPDATE",
                    (service_id,),
                )
            ).fetchone()
            if (
                current["last_checked_at"] is not None
                and sample.checked_at <= current["last_checked_at"]
            ):
                return
            status, failures = advance_status(
                current["status"], current["consecutive_failures"], sample.ok, threshold
            )
            await conn.execute(
                """
                INSERT INTO http_check (service_id, checked_at, ok, latency_ms, http_status, error_kind)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    service_id,
                    sample.checked_at,
                    sample.ok,
                    sample.latency_ms,
                    sample.http_status,
                    sample.error_kind,
                ),
            )
            await conn.execute(
                """
                UPDATE service SET status = %s, consecutive_failures = %s, last_checked_at = %s,
                    last_latency_ms = %s, last_http_status = %s WHERE id = %s
                """,
                (
                    status,
                    failures,
                    sample.checked_at,
                    sample.latency_ms,
                    sample.http_status,
                    service_id,
                ),
            )
            if status == "offline" and current["status"] != "offline":
                await conn.execute(
                    "INSERT INTO incident (service_id, opened_at) VALUES (%s, %s)",
                    (service_id, sample.checked_at),
                )
            elif status == "online" and current["status"] == "offline":
                await conn.execute(
                    "UPDATE incident SET closed_at = %s WHERE service_id = %s AND closed_at IS NULL",
                    (sample.checked_at, service_id),
                )

    async def dashboard(self, ids):
        async with self.pool.connection() as conn:
            await conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            services = await (
                await conn.execute(
                    """
                    SELECT s.id, s.name, s.status, s.consecutive_failures, s.last_checked_at,
                        s.last_latency_ms, s.last_http_status,
                        COALESCE(history.recent, ARRAY[]::boolean[]) AS recent
                    FROM service s
                    CROSS JOIN LATERAL (
                        SELECT array_agg(h.ok ORDER BY h.checked_at, h.id) AS recent
                        FROM (
                            SELECT id, checked_at, ok FROM http_check WHERE service_id = s.id
                            ORDER BY checked_at DESC, id DESC LIMIT 24
                        ) h
                    ) history
                    WHERE s.id = ANY(%s) ORDER BY s.name, s.id
                    """,
                    (ids,),
                )
            ).fetchall()
            metrics = await (
                await conn.execute(
                    """
                    SELECT count(*) AS samples, round(100 * avg(ok::int), 2)::float8 AS uptime,
                        round(percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)
                              FILTER (WHERE ok))::integer AS p95_ms
                    FROM http_check WHERE service_id = ANY(%s) AND checked_at >= now() - interval '24 hours'
                    """,
                    (ids,),
                )
            ).fetchone()
            incidents = await (
                await conn.execute(
                    """
                    SELECT i.id, s.name AS service_name, i.service_id, i.opened_at, i.closed_at
                    FROM incident i JOIN service s ON s.id = i.service_id
                    WHERE i.service_id = ANY(%s)
                    ORDER BY (i.closed_at IS NOT NULL), i.opened_at DESC, i.id DESC LIMIT 30
                    """,
                    (ids,),
                )
            ).fetchall()
        return services, metrics, incidents

    async def history(self, service_id: str, limit: int):
        async with self.pool.connection() as conn:
            rows = await (
                await conn.execute(
                    """
                    SELECT checked_at, ok, latency_ms, http_status, error_kind FROM http_check
                    WHERE service_id = %s ORDER BY checked_at DESC, id DESC LIMIT %s
                    """,
                    (service_id, limit),
                )
            ).fetchall()
        return list(reversed(rows))
