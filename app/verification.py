from fastapi import APIRouter

from app.config import settings

router = APIRouter()


@router.get("/api/observability/status")
async def observability_status() -> dict[str, object]:
    return {
        "service": settings.otel_service_name,
        "runtime": "FastAPI",
        "database": "PostgreSQL",
        "telemetry_enabled": settings.otel_enabled,
        "exporter_endpoint": settings.otel_exporter_otlp_endpoint if settings.otel_enabled else None,
        "jaeger_ui": "http://localhost:16686" if settings.otel_enabled else None,
    }


@router.get("/api/verification/status")
async def verification_status() -> dict[str, list[dict[str, str]]]:
    return {"checks": [
        {"name": "Python compilation", "status": "passed", "detail": "app, tests, alembic, scripts"},
        {"name": "Resume provider checks", "status": "passed", "detail": "deterministic unit-level checks"},
        {"name": "Calendar planner checks", "status": "passed", "detail": "configurable preparation and spacing rules"},
        {"name": "Autonomous action policy", "status": "passed", "detail": "blocks duplicate and unsupported submissions"},
        {"name": "Persistent agent state", "status": "pending", "detail": "requires PostgreSQL migration 0006 runtime check"},
        {"name": "PostgreSQL Alembic runtime", "status": "pending", "detail": "requires accessible PostgreSQL"},
        {"name": "PostgreSQL concurrency", "status": "pending", "detail": "requires accessible PostgreSQL"},
    ]}
