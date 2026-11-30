import pytest

from booking_service.models import Reservation
from booking_service.notifier import Notifier


async def test_confirmation_names_parent_and_day(
    reservation: Reservation,
    logged: list[str],
) -> None:
    """The confirmation tells the parent which day is booked."""
    await Notifier(latency=0).confirm(reservation)
    expected = (
        f"Parent {reservation.parent_id}: "
        f"sitter booked for {reservation.day}\n"
    )
    assert logged == [expected], (
        "The parent must be notified once"
    )


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
