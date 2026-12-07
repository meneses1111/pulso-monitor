import os
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

ROOT = Path(__file__).resolve().parents[2]
DEMO_ID = "demo-service"


class Target(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,39}$")
    name: str = Field(min_length=1, max_length=80)
    url: HttpUrl

    @field_validator("url")
    @classmethod
    def validate_url(cls, url: HttpUrl) -> HttpUrl:
        if url.username is not None or url.password is not None or url.fragment is not None:
            raise ValueError("Usa una URL HTTP sin credenciales ni fragmento.")
        return url


class Schedule(BaseModel):
    interval_seconds: int = Field(default=15, ge=2, le=300)
    timeout_seconds: float = Field(default=3, gt=0, le=15)
    failure_threshold: int = Field(default=2, ge=1, le=10)
    targets: list[Target] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_schedule(self):
        ids = [target.id for target in self.targets]
        if DEMO_ID in ids or len(set(ids)) != len(ids):
            raise ValueError("Usa identificadores únicos y reserva demo-service para la demo.")
        if self.timeout_seconds > self.interval_seconds:
            raise ValueError("El límite de una comprobación debe caber en el intervalo.")
        return self


@dataclass(frozen=True)
class Settings:
    dsn: str
    schedule: Schedule
    web_dir: Path = ROOT / "frontend" / "dist"
    demo_port: int | None = None

    @classmethod
    def from_environment(cls):
        path = Path(os.getenv("PULSO_CONFIG", ROOT / "config" / "targets.example.json"))
        demo_port = (
            int(os.getenv("UVICORN_PORT", "8091")) if os.getenv("PULSO_DEMO") == "1" else None
        )
        schedule = Schedule.model_validate_json(path.read_bytes())
        if turnos_url := os.getenv("PULSO_TURNOS_URL"):
            target = Target(
                id="turnos-api",
                name="Turnos API",
                url=turnos_url.rstrip("/") + "/api/v1/resources",
            )
            other_targets = [item for item in schedule.targets if item.id != target.id]
            schedule = Schedule.model_validate(
                {
                    **schedule.model_dump(),
                    "targets": [*other_targets, target],
                }
            )
        return cls(
            os.environ["PULSO_DSN"],
            schedule,
            demo_port=demo_port,
        )

    @property
    def targets(self) -> list[Target]:
        if self.demo_port is None:
            return self.schedule.targets
        demo = Target(
            id=DEMO_ID,
            name="Servicio de demostración",
            url=f"http://127.0.0.1:{self.demo_port}/_demo/probe",
        )
        return [*self.schedule.targets, demo]
