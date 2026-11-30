import httpx2
import pytest

from booking_service.bench import Report, bench


async def test_bench_counts_every_request(
    async_client: httpx2.AsyncClient,
    users: int,
    requests_per_user: int,
) -> None:
    """The benchmark sends every request and reports no failure."""
    report = await bench(async_client, users, requests_per_user)
    assert report.requests == users * requests_per_user, (
        "Every simulated parent must send all its requests"
    )
    assert report.failures == 0, (
        "The service must answer every request"
    )
    assert report.p50 <= report.p95 <= report.p99, (
        "Percentiles must grow"
    )


def test_report_reads_as_one_line(
    report: Report,
    report_text: str,
) -> None:
    """The report prints its throughput and latency percentiles."""
    assert str(report) == report_text, (
        "The report must read as one line"
    )


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
