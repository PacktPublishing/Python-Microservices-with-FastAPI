from unittest.mock import patch

import pytest
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

from booking_service.config import TelemetrySettings
from booking_service.telemetry import (
    SERVICE,
    setup,
    tracer_provider,
)


def test_provider_names_the_service() -> None:
    """The provider's resource carries the service name."""
    provider = tracer_provider(TelemetrySettings(console=True))
    name = provider.resource.attributes["service.name"]
    assert name == SERVICE, "Spans must name the service"


def test_setup_installs_a_provider_once() -> None:
    """Setup installs a provider only when none is installed."""
    with (
        patch.object(
            trace,
            "get_tracer_provider",
            return_value=trace.ProxyTracerProvider(),
        ),
        patch.object(trace, "set_tracer_provider") as installed,
    ):
        setup(TelemetrySettings())
    installed.assert_called_once()
    with (
        patch.object(
            trace,
            "get_tracer_provider",
            return_value=TracerProvider(),
        ),
        patch.object(trace, "set_tracer_provider") as replaced,
    ):
        setup(TelemetrySettings())
    replaced.assert_not_called()


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
