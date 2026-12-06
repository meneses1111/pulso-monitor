CREATE TABLE service (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'online', 'offline')),
    consecutive_failures INTEGER NOT NULL DEFAULT 0 CHECK (consecutive_failures >= 0),
    last_checked_at TIMESTAMPTZ,
    last_latency_ms INTEGER CHECK (last_latency_ms >= 0),
    last_http_status SMALLINT
);

CREATE TABLE http_check (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    service_id TEXT NOT NULL REFERENCES service (id),
    checked_at TIMESTAMPTZ NOT NULL,
    ok BOOLEAN NOT NULL,
    latency_ms INTEGER NOT NULL CHECK (latency_ms >= 0),
    http_status SMALLINT CHECK (http_status BETWEEN 100 AND 599),
    error_kind TEXT CHECK (error_kind IN ('timeout', 'network', 'http')),
    CHECK ((ok AND http_status BETWEEN 200 AND 299 AND http_status IS NOT NULL AND error_kind IS NULL)
           OR (NOT ok AND error_kind IS NOT NULL))
);

CREATE INDEX http_check_service_time ON http_check (service_id, checked_at DESC, id DESC);

CREATE TABLE incident (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    service_id TEXT NOT NULL REFERENCES service (id),
    opened_at TIMESTAMPTZ NOT NULL,
    closed_at TIMESTAMPTZ CHECK (closed_at >= opened_at)
);

CREATE UNIQUE INDEX incident_one_open_per_service ON incident (service_id) WHERE closed_at IS NULL;
CREATE INDEX incident_service_time ON incident (service_id, opened_at DESC);
