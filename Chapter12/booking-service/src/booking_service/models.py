from datetime import date

from pydantic import BaseModel, Field


class Sitter(BaseModel):
    """A babysitter and their hourly rate."""

    sitter_id: int
    name: str
    city: str
    rate: float = Field(gt=0)


class Offer(Sitter):
    """A free sitter with the price of the requested session."""

    price: float = Field(gt=0)


class ReservationRequest(BaseModel):
    """What a parent sends to book a sitter."""

    parent_id: int
    sitter_id: int
    day: date
    hours: int = Field(gt=0, le=12)


class Reservation(ReservationRequest):
    """A booked session."""

    reservation_id: int
