"""Optional OpenTelemetry setup.

Telemetry is deliberately inactive unless the OpenTelemetry packages are installed
and OTEL_ENABLED=true. No request or document payloads are recorded here.
"""

from app.config import settings


def configure_telemetry(app) -> None:
    if not settings.otel_enabled:
        return
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
        from app.db import engine
    except ImportError:
        return
    FastAPIInstrumentor.instrument_app(app)
    SQLAlchemyInstrumentor().instrument(engine=engine)

