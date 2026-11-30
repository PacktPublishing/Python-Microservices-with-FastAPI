import pytest
from fastapi.testclient import TestClient

from booking_service.api import jsonl
from booking_service.config import Settings
from booking_service.models import Reservation
from booking_service.store import Store


def test_export_streams_every_reservation(
    client: TestClient,
    settings: Settings,
) -> None:
    """The export sends one JSON line per reservation."""
    with client.stream("GET", "/reservations/export") as response:
        assert (
            response.headers["content-type"]
            == "application/jsonl"
        ), "The export must be JSON Lines"
        reservations = [
            Reservation.model_validate_json(line)
            for line in response.iter_lines()
        ]
    ids = [r.reservation_id for r in reservations]
    assert ids == list(range(settings.data.reservations)), (
        "Every reservation must be exported once, in order"
    )


async def test_export_sends_one_chunk_per_page(
    store: Store,
    page_size: int,
    settings: Settings,
) -> None:
    """Every chunk but the last holds a full page of lines."""
    chunks = [
        chunk
        async for chunk in jsonl(store.reservations(), page_size)
    ]
    sizes = [chunk.count(b"\n") for chunk in chunks]
    assert sum(sizes) == settings.data.reservations, (
        "The chunks must hold every reservation"
    )
    assert set(sizes[:-1]) == {page_size}, (
        "Every chunk but the last must hold a full page"
    )


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
