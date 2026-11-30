from unittest.mock import AsyncMock, patch

import pytest

from booking_service.__main__ import main
from booking_service.bench import Report


def test_serve_runs_uvicorn() -> None:
    """`serve` hands the application to Uvicorn."""
    with patch("booking_service.__main__.uvicorn.run") as run:
        main(["serve"])
    run.assert_called_once()


def test_bench_reports_the_run(report: Report) -> None:
    """`bench` runs the benchmark against the configured server."""
    with patch(
        "booking_service.__main__.bench",
        AsyncMock(return_value=report),
    ) as bench:
        main(["bench", "--users", "2", "--requests", "3"])
    bench.assert_awaited_once()
    assert bench.await_args is not None, "The benchmark must run"
    assert bench.await_args.args[1:] == (2, 3), (
        "The benchmark must use the command-line options"
    )


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
