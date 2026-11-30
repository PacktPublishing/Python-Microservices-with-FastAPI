from booking_service.models import Reservation
from booking_service.notifier import Notifier


class RecordingNotifier(Notifier):
    """A notifier that records the reservations it confirms."""

    def __init__(self) -> None:
        """Start with no confirmed reservation."""
        super().__init__(latency=0)
        self.confirmed: list[Reservation] = []

    async def confirm(self, reservation: Reservation) -> None:
        """Record the reservation instead of notifying anyone.

        Args:
            reservation (Reservation):
                The reservation to confirm.
        """
        self.confirmed.append(reservation)
