from loguru import logger
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
)

from booking_service.config import TelemetrySettings

SERVICE = "booking-service"


def tracer_provider(
    settings: TelemetrySettings,
) -> TracerProvider:
    """Build the service's tracer provider.

    Args:
        settings (TelemetrySettings):
            Which exporters to add.

    Returns:
        TracerProvider:
            The configured provider.
    """
    resource = Resource.create({"service.name": SERVICE})
    provider = TracerProvider(resource=resource)
    if settings.console:
        exporter = ConsoleSpanExporter()
        provider.add_span_processor(BatchSpanProcessor(exporter))
    return provider


def setup(settings: TelemetrySettings) -> None:
    """Install the global tracer provider, unless one is installed already.

    Args:
        settings (TelemetrySettings):
            Which exporters to add.
    """
    if isinstance(trace.get_tracer_provider(), TracerProvider):
        logger.debug("Tracing is already set up")
        return
    trace.set_tracer_provider(tracer_provider(settings))
    logger.info("Tracing set up for {}", SERVICE)
