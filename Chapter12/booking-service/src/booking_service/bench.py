import asyncio
import random
import statistics
import time
from datetime import timedelta

import httpx2
from pydantic import BaseModel

from booking_service.store import CITIES, FIRST_DAY


class Report(BaseModel):
    """The outcome of a benchmark run."""

    requests: int
    failures: int
    seconds: float
    p50: float
    p95: float
    p99: float

    def __str__(self) -> str:
        """Summarize the run in one line.

        Returns:
            str:
                Requests, failures, throughput and latency percentiles.
        """
        rate = self.requests / self.seconds
        return (
            f"{self.requests} requests, {self.failures} failed, "
            f"{rate:.0f} req/s, p50 {self.p50:.0f} ms, "
            f"p95 {self.p95:.0f} ms, p99 {self.p99:.0f} ms"
        )


async def parent(
    client: httpx2.AsyncClient,
    requests: int,
    latencies: list[float],
) -> int:
    """Act as one parent who asks for availability again and again.

    Args:
        client (httpx2.AsyncClient):
            A client of the service.

        requests (int):
            Requests to send, one after the other.

        latencies (list[float]):
            Where each request's latency, in seconds, is appended.

    Returns:
        int:
            The requests that failed.
    """
    failures = 0
    for _ in range(requests):
        day = FIRST_DAY + timedelta(random.randrange(365))
        params: dict[str, str | int] = {
            "city": random.choice(CITIES),
            "day": day.isoformat(),
            "hours": 3,
        }
        start = time.perf_counter()
        response = await client.get(
            "/availability",
            params=params,
        )
        latencies.append(time.perf_counter() - start)
        failures += response.is_error
    return failures


async def bench(
    client: httpx2.AsyncClient,
    users: int,
    requests: int,
) -> Report:
    """Load the service with many parents at once.

    Args:
        client (httpx2.AsyncClient):
            A client of the service.

        users (int):
            Parents asking at the same time.

        requests (int):
            Requests each parent sends.

    Returns:
        Report:
            What the run measured.
    """
    latencies: list[float] = []
    start = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        tasks = [
            group.create_task(
                parent(client, requests, latencies),
            )
            for _ in range(users)
        ]
    seconds = time.perf_counter() - start
    centiles = statistics.quantiles(latencies, n=100)
    return Report(
        requests=len(latencies),
        failures=sum(task.result() for task in tasks),
        seconds=seconds,
        p50=centiles[49] * 1000,
        p95=centiles[94] * 1000,
        p99=centiles[98] * 1000,
    )
