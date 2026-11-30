import asyncio

from loguru import logger

from booking_service.models import Reservation


class Notifier:
    """Notifies parents, slowly, like a real email or SMS provider."""

    def __init__(self, latency: float) -> None:
        """Configure the notifier.

        Args:
            latency (float):
                Seconds each notification takes.
        """
        self.latency = latency

    async def confirm(self, reservation: Reservation) -> None:
        """Tell the parent that their reservation is confirmed.

        Args:
            reservation (Reservation):
                The new reservation.
        """
        await asyncio.sleep(self.latency)
        logger.info(
            "Parent {}: sitter booked for {}",
            reservation.parent_id,
            reservation.day,
        )
