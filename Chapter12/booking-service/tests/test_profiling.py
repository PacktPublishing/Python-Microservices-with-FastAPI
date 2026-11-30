from datetime import date

import pytest
from fastapi.testclient import TestClient


def test_profile_is_returned_on_demand(
    profiling_client: TestClient,
    city: str,
    day: date,
    hours: int,
) -> None:
    """With profiling on, `profile` returns the profile of the request."""
    params: dict[str, str | int] = {
        "city": city,
        "day": day.isoformat(),
        "hours": hours,
    }
    plain = profiling_client.get("/availability", params=params)
    profiled = profiling_client.get(
        "/availability",
        params={**params, "profile": 1},
    )
    assert plain.headers["content-type"] == "application/json", (
        "Requests that don't ask for a profile must be answered normally"
    )
    assert profiled.headers["content-type"].startswith(
        "text/plain",
    ), (
        "Requests that ask for a profile must get the profile as text"
    )


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
