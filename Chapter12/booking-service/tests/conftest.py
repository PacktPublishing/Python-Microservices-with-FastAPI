import asyncio
import os
import socket
import subprocess
import sys
import time
from collections.abc import AsyncIterator, Iterator
from datetime import date

import httpx2
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from loguru import logger
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    SimpleSpanProcessor,
)
from opentelemetry.sdk.trace.export import (
    in_memory_span_exporter as memory,
)

from booking_fakes import RecordingNotifier
from booking_service.api import create_app, get_notifier
from booking_service.bench import Report
from booking_service.config import (
    DataSettings,
    LatencySettings,
    Settings,
    TelemetrySettings,
)
from booking_service.models import (
    Offer,
    Reservation,
    ReservationRequest,
)
from booking_service.store import Store
from booking_service.telemetry import setup


@pytest.fixture(scope="session")
def exporter() -> memory.InMemorySpanExporter:
    """An in-memory exporter attached to the global tracer provider."""
    setup(TelemetrySettings())
    provider = trace.get_tracer_provider()
    assert isinstance(provider, TracerProvider), (
        "Tracing must be set up"
    )
    exporter = memory.InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return exporter


@pytest.fixture
def spans(
    exporter: memory.InMemorySpanExporter,
) -> Iterator[memory.InMemorySpanExporter]:
    """The in-memory exporter, emptied before and after each test."""
    exporter.clear()
    yield exporter
    exporter.clear()


@pytest.fixture
def settings() -> Settings:
    """A small platform with no simulated latency."""
    return Settings(
        data=DataSettings(sitters=50, reservations=500),
        latency=LatencySettings(
            store=0,
            pricing=0,
            notification=0,
        ),
    )


@pytest.fixture
def store(settings: Settings) -> Store:
    """The store the application builds from the settings."""
    return Store.simulate(settings.data, settings.latency.store)


@pytest.fixture
def city() -> str:
    """A city of the simulation."""
    return "Rome"


@pytest.fixture
def day() -> date:
    """A day of the simulated year."""
    return date(2026, 3, 14)


@pytest.fixture
def hours() -> int:
    """Hours of a babysitting session."""
    return 3


@pytest.fixture
def fee() -> float:
    """The fee the pricing client adds to the sitter's rate."""
    return 0.1


@pytest.fixture
def booked(store: Store, day: date) -> set[int]:
    """Sitters with a reservation on the day."""
    return asyncio.run(store.booked(day))


@pytest.fixture
def free_in_city(
    store: Store,
    city: str,
    booked: set[int],
) -> set[int]:
    """Sitters of the city with no reservation on the day."""
    sitters = asyncio.run(store.sitters(city))
    return {s.sitter_id for s in sitters} - booked


@pytest.fixture
def free_sitter(settings: Settings, booked: set[int]) -> int:
    """A sitter with no reservation on the day."""
    return min(set(range(settings.data.sitters)) - booked)


@pytest.fixture
def parent_id() -> int:
    """The parent who books."""
    return 7


@pytest.fixture
def request_body(
    parent_id: int,
    free_sitter: int,
    day: date,
    hours: int,
) -> ReservationRequest:
    """A reservation of the free sitter on the day."""
    return ReservationRequest(
        parent_id=parent_id,
        sitter_id=free_sitter,
        day=day,
        hours=hours,
    )


@pytest.fixture
def notifier() -> RecordingNotifier:
    """A notifier that records what it confirms."""
    return RecordingNotifier()


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    """The booking service."""
    return create_app(settings)


@pytest.fixture
def client(
    app: FastAPI,
    notifier: RecordingNotifier,
) -> Iterator[TestClient]:
    """A client of the application, with the recording notifier."""
    app.dependency_overrides[get_notifier] = lambda: notifier
    with TestClient(app) as client:
        yield client


@pytest.fixture
def profiling_client(settings: Settings) -> Iterator[TestClient]:
    """A client of the application with profiling enabled."""
    settings.server.profiling = True
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
async def async_client(
    app: FastAPI,
) -> AsyncIterator[httpx2.AsyncClient]:
    """An async client of the running application, without a server."""
    async with app.router.lifespan_context(app):
        transport = httpx2.ASGITransport(app=app)
        async with httpx2.AsyncClient(
            base_url="http://booking",
            transport=transport,
        ) as client:
            yield client


@pytest.fixture
def offers(
    client: TestClient,
    city: str,
    day: date,
    hours: int,
) -> list[Offer]:
    """The offers of the availability endpoint."""
    response = client.get(
        "/availability",
        params={"city": city, "day": day, "hours": hours},
    )
    return [Offer(**offer) for offer in response.json()]


@pytest.fixture
def page_size() -> int:
    """Lines per chunk of the export, smaller than the reservations."""
    return 64


@pytest.fixture
def users() -> int:
    """Parents the benchmark simulates."""
    return 3


@pytest.fixture
def requests_per_user() -> int:
    """Requests each simulated parent sends."""
    return 4


@pytest.fixture
def report() -> Report:
    """A benchmark report."""
    return Report(
        requests=100,
        failures=0,
        seconds=2,
        p50=10,
        p95=20,
        p99=30,
    )


@pytest.fixture
def report_text() -> str:
    """How the report is printed."""
    return (
        "100 requests, 0 failed, 50 req/s, "
        "p50 10 ms, p95 20 ms, p99 30 ms"
    )


@pytest.fixture
def logged() -> Iterator[list[str]]:
    """Messages logged while the test runs."""
    messages: list[str] = []
    sink = logger.add(messages.append, format="{message}")
    yield messages
    logger.remove(sink)


@pytest.fixture
def reservation(request_body: ReservationRequest) -> Reservation:
    """A reservation made from the request."""
    return Reservation(
        reservation_id=1,
        **request_body.model_dump(),
    )


@pytest.fixture
def environment() -> dict[str, str]:
    """Environment of a small, fast service on a free port."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    return {
        **os.environ,
        "BOOKING_SERVER_PORT": str(port),
        "BOOKING_DATA_RESERVATIONS": "1000",
        "BOOKING_LATENCY_STORE": "0",
        "BOOKING_LATENCY_PRICING": "0",
    }


@pytest.fixture
def server(environment: dict[str, str]) -> Iterator[str]:
    """The service, running in a subprocess until the test ends."""
    process = subprocess.Popen(
        [sys.executable, "-m", "booking_service", "serve"],
        env=environment,
    )
    url = f"http://127.0.0.1:{environment['BOOKING_SERVER_PORT']}"
    for _ in range(100):
        try:
            httpx2.get(f"{url}/docs")
            break
        except httpx2.TransportError:
            time.sleep(0.1)
    yield url
    process.terminate()
    process.wait()
