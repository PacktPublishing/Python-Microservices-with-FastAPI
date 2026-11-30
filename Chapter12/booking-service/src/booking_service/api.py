import asyncio
from collections.abc import AsyncIterable, AsyncIterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    status,
)
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from booking_service.config import Settings
from booking_service.models import (
    Offer,
    Reservation,
    ReservationRequest,
)
from booking_service.notifier import Notifier
from booking_service.pricing import PricingClient
from booking_service.profiling import profile
from booking_service.store import SitterBooked, Store
from booking_service.telemetry import setup

router = APIRouter()


def get_store(request: Request) -> Store:
    """Return the application's store.

    Args:
        request (Request):
            The current request.

    Returns:
        Store:
            The store built at startup.
    """
    store: Store = request.app.state.store
    return store


def get_pricing(request: Request) -> PricingClient:
    """Return the application's pricing client.

    Args:
        request (Request):
            The current request.

    Returns:
        PricingClient:
            The client built at startup.
    """
    pricing: PricingClient = request.app.state.pricing
    return pricing


def get_notifier(request: Request) -> Notifier:
    """Return the application's notifier.

    Args:
        request (Request):
            The current request.

    Returns:
        Notifier:
            The notifier built at startup.
    """
    notifier: Notifier = request.app.state.notifier
    return notifier


StoreDep = Annotated[Store, Depends(get_store)]
PricingDep = Annotated[PricingClient, Depends(get_pricing)]
NotifierDep = Annotated[Notifier, Depends(get_notifier)]


@router.get("/availability")
async def availability(
    city: str,
    day: date,
    hours: int,
    store: StoreDep,
    pricing: PricingDep,
) -> list[Offer]:
    """List the sitters free in a city on a day, with their price.

    Args:
        city (str):
            The city to search.

        day (date):
            The day of the session.

        hours (int):
            The length of the session.

        store (Store):
            The platform's data.

        pricing (PricingClient):
            The pricing provider.

    Returns:
        list[Offer]:
            One offer per free sitter.
    """
    async with asyncio.TaskGroup() as group:
        sitters = group.create_task(store.sitters(city))
        booked = group.create_task(store.booked(day))
    free = [
        sitter
        for sitter in sitters.result()
        if sitter.sitter_id not in booked.result()
    ]
    prices = await run_in_threadpool(
        pricing.quote,
        [sitter.rate for sitter in free],
        hours,
    )
    return [
        Offer(**sitter.model_dump(), price=price)
        for sitter, price in zip(free, prices, strict=True)
    ]


@router.post(
    "/reservations",
    status_code=status.HTTP_201_CREATED,
)
async def reserve(
    request: ReservationRequest,
    store: StoreDep,
    notifier: NotifierDep,
    tasks: BackgroundTasks,
) -> Reservation:
    """Book a sitter, then notify the parent in the background.

    Args:
        request (ReservationRequest):
            The parent's request.

        store (Store):
            The platform's data.

        notifier (Notifier):
            Sends the confirmation.

        tasks (BackgroundTasks):
            Work to run after the response.

    Returns:
        Reservation:
            The new reservation.
    """
    try:
        reservation = await store.add(request)
    except SitterBooked:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "The sitter is already booked on that day.",
        ) from None
    tasks.add_task(notifier.confirm, reservation)
    return reservation


async def jsonl(
    reservations: AsyncIterable[Reservation],
    size: int = 1000,
) -> AsyncIterator[bytes]:
    """Encode reservations as JSON Lines, one chunk per page.

    Args:
        reservations (AsyncIterable[Reservation]):
            The reservations to encode.

        size (int):
            Lines per chunk.

    Returns:
        AsyncIterator[bytes]:
            Chunks of JSON Lines.
    """
    lines: list[bytes] = []
    async for reservation in reservations:
        lines.append(reservation.model_dump_json().encode())
        if len(lines) == size:
            yield b"\n".join(lines) + b"\n"
            lines = []
    if lines:
        yield b"\n".join(lines) + b"\n"


@router.get("/reservations/export")
async def export(store: StoreDep) -> StreamingResponse:
    """Stream every reservation as JSON Lines.

    Args:
        store (Store):
            The platform's data.

    Returns:
        StreamingResponse:
            The streamed export.
    """
    return StreamingResponse(
        jsonl(store.reservations()),
        media_type="application/jsonl",
    )


def create_app(settings: Settings) -> FastAPI:
    """Build the booking service.

    Args:
        settings (Settings):
            The service's settings.

    Returns:
        FastAPI:
            The application.
    """
    setup(settings.telemetry)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Build the store, the pricing client and the notifier for the app's lifetime.

        Args:
            app (FastAPI):
                The application starting up.

        Returns:
            AsyncIterator[None]:
                Control while the application runs.
        """
        latency = settings.latency
        app.state.store = Store.simulate(
            settings.data,
            latency.store,
        )
        app.state.pricing = PricingClient(latency.pricing)
        app.state.notifier = Notifier(latency.notification)
        yield

    app = FastAPI(title="Booking service", lifespan=lifespan)
    app.include_router(router)
    if settings.server.profiling:
        app.middleware("http")(profile)
    return app
