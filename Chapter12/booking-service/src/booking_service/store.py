import asyncio
import random
from collections import defaultdict
from collections.abc import AsyncIterator
from datetime import date, timedelta
from typing import Self

from loguru import logger
from opentelemetry import trace

from booking_service.config import DataSettings
from booking_service.models import (
    Reservation,
    ReservationRequest,
    Sitter,
)

CITIES = ("Rome", "Milan", "Turin", "Naples", "Bologna")
FIRST_DAY = date(2026, 1, 1)
tracer = trace.get_tracer(__name__)


class SitterBooked(Exception):
    """Raised when a sitter already has a reservation on the day."""

    pass


class Store:
    """In-memory sitters and reservations, read with a simulated latency."""

    def __init__(
        self,
        sitters: list[Sitter],
        reservations: list[Reservation],
        latency: float,
    ) -> None:
        """Index the sitters by city and the bookings by day.

        Args:
            sitters (list[Sitter]):
                Every sitter of the platform.

            reservations (list[Reservation]):
                Every reservation of the platform.

            latency (float):
                Seconds each read takes.
        """
        self.latency = latency
        self._reservations = reservations
        self._by_city: dict[str, list[Sitter]] = defaultdict(
            list,
        )
        self._by_day: dict[date, set[int]] = defaultdict(set)
        for sitter in sitters:
            self._by_city[sitter.city].append(sitter)
        for reservation in reservations:
            self._by_day[reservation.day].add(
                reservation.sitter_id,
            )

    @classmethod
    def simulate(
        cls,
        data: DataSettings,
        latency: float,
    ) -> Self:
        """Simulate a year of sitters and reservations.

        Args:
            data (DataSettings):
                Sizes and seed of the simulation.

            latency (float):
                Seconds each store read takes.

        Returns:
            Self:
                The store holding the simulated data.
        """
        rng = random.Random(data.seed)
        sitters = [
            Sitter(
                sitter_id=sitter_id,
                name=f"Sitter {sitter_id}",
                city=rng.choice(CITIES),
                rate=round(rng.uniform(10, 25), 2),
            )
            for sitter_id in range(data.sitters)
        ]
        reservations = [
            Reservation(
                reservation_id=reservation_id,
                parent_id=rng.randrange(5000),
                sitter_id=rng.randrange(data.sitters),
                day=FIRST_DAY + timedelta(rng.randrange(365)),
                hours=rng.randint(1, 8),
            )
            for reservation_id in range(data.reservations)
        ]
        logger.info(
            "Simulated {} reservations",
            len(reservations),
        )
        return cls(sitters, reservations, latency)

    async def sitters(self, city: str) -> list[Sitter]:
        """Read the sitters of a city.

        Args:
            city (str):
                The city to search.

        Returns:
            list[Sitter]:
                The sitters who work in the city.
        """
        with tracer.start_as_current_span("store.sitters"):
            await asyncio.sleep(self.latency)
        return self._by_city[city]

    async def booked(self, day: date) -> set[int]:
        """Read the sitters booked on a day.

        Args:
            day (date):
                The day to check.

        Returns:
            set[int]:
                The identifiers of the booked sitters.
        """
        with tracer.start_as_current_span("store.booked"):
            await asyncio.sleep(self.latency)
        return self._by_day[day]

    async def add(
        self,
        request: ReservationRequest,
    ) -> Reservation:
        """Book a sitter, unless they are booked on that day already.

        Args:
            request (ReservationRequest):
                The parent's request.

        Returns:
            Reservation:
                The new reservation.
        """
        await asyncio.sleep(self.latency)
        booked = self._by_day[request.day]
        if request.sitter_id in booked:
            raise SitterBooked(request.sitter_id)
        reservation = Reservation(
            reservation_id=len(self._reservations),
            **request.model_dump(),
        )
        self._reservations.append(reservation)
        booked.add(reservation.sitter_id)
        return reservation

    async def reservations(
        self,
        page: int = 1000,
    ) -> AsyncIterator[Reservation]:
        """Read every reservation, one page at a time.

        Args:
            page (int):
                Reservations read per round trip.

        Returns:
            AsyncIterator[Reservation]:
                The reservations, in the order they were made.
        """
        for start in range(0, len(self._reservations), page):
            await asyncio.sleep(self.latency)
            for reservation in self._reservations[
                start : start + page
            ]:
                yield reservation
