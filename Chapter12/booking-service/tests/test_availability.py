import pytest
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)

from booking_service.models import Offer


def test_offers_free_sitters_of_the_city(
    offers: list[Offer],
    free_in_city: set[int],
) -> None:
    """Availability lists the city's sitters that are free on the day."""
    assert {o.sitter_id for o in offers} == free_in_city, (
        "Every free sitter of the city, and only them, must be offered"
    )


def test_prices_include_hours_and_fee(
    offers: list[Offer],
    hours: int,
    fee: float,
) -> None:
    """Each price is the sitter's rate, times the hours, plus the fee."""
    for offer in offers:
        expected = round(offer.rate * hours * (1 + fee), 2)
        assert offer.price == expected, (
            f"Sitter {offer.sitter_id} must cost {expected}"
        )


def test_store_reads_run_concurrently(
    spans: InMemorySpanExporter,
    offers: list[Offer],
) -> None:
    """The two store reads start before either of them ends."""
    assert offers, "The day must have free sitters"
    reads = [
        span
        for span in spans.get_finished_spans()
        if span.name in {"store.sitters", "store.booked"}
    ]
    starts = [span.start_time or 0 for span in reads]
    ends = [span.end_time or 0 for span in reads]
    assert len(reads) == 2, "Both store reads must be traced"
    assert max(starts) < min(ends), (
        "Each store read must start before the other one ends"
    )


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
