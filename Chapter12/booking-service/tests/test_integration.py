import subprocess
import sys

import pytest


@pytest.mark.integration
def test_bench_measures_the_running_service(
    server: str,
    environment: dict[str, str],
) -> None:
    """`bench` loads the service that `serve` runs, without failures."""
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "booking_service",
            "bench",
            "--users",
            "5",
            "--requests",
            "4",
        ],
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
    assert server.startswith("http://"), (
        "The service must be running"
    )
    assert "20 requests, 0 failed" in result.stderr, (
        "Every request of the benchmark must succeed"
    )


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
