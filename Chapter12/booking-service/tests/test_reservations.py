import pytest
from fastapi import FastAPI, Request, status
from fastapi.testclient import TestClient

from booking_fakes import RecordingNotifier
from booking_service.api import get_notifier
from booking_service.models import Reservation, ReservationRequest
from booking_service.notifier import Notifier


def test_reservation_notifies_the_parent(
    client: TestClient,
    request_body: ReservationRequest,
    notifier: RecordingNotifier,
) -> None:
    """A reservation is created, then the parent is notified."""
    response = client.post(
        "/reservations",
        json=request_body.model_dump(mode="json"),
    )
    assert response.status_code == status.HTTP_201_CREATED, (
        "A free sitter must be booked"
    )
    reservation = Reservation(**response.json())
    assert reservation.sitter_id == request_body.sitter_id, (
        "The reservation must be for the requested sitter"
    )
    assert notifier.confirmed == [reservation], (
        "The background task must confirm the reservation"
    )


def test_booked_sitter_is_refused(
    client: TestClient,
    request_body: ReservationRequest,
    notifier: RecordingNotifier,
) -> None:
    """Booking the same sitter twice on a day fails with a conflict."""
    body = request_body.model_dump(mode="json")
    client.post("/reservations", json=body)
    response = client.post("/reservations", json=body)
    assert response.status_code == status.HTTP_409_CONFLICT, (
        "A booked sitter must not be booked again"
    )
    assert len(notifier.confirmed) == 1, (
        "Only the first reservation must be confirmed"
    )


def test_app_provides_a_notifier(app: FastAPI) -> None:
    """While the app runs, its dependency returns the app's notifier."""
    with TestClient(app):
        notifier = get_notifier(
            Request({"type": "http", "app": app}),
        )
        assert isinstance(notifier, Notifier), (
            "The app must build a notifier when it starts"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
