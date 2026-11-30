import time

from opentelemetry import trace

tracer = trace.get_tracer(__name__)


class PricingClient:
    """A blocking client of the pricing provider."""

    def __init__(self, latency: float, fee: float = 0.1) -> None:
        """Configure the client.

        Args:
            latency (float):
                Seconds each call takes.

            fee (float):
                Share of the price the platform keeps.
        """
        self.latency = latency
        self.fee = fee

    def quote(
        self,
        rates: list[float],
        hours: int,
    ) -> list[float]:
        """Price a session with each sitter, blocking the calling thread.

        Args:
            rates (list[float]):
                Hourly rate of each sitter.

            hours (int):
                Length of the session.

        Returns:
            list[float]:
                The price of the session with each sitter.
        """
        with tracer.start_as_current_span("pricing.quote"):
            time.sleep(self.latency)
        return [
            round(rate * hours * (1 + self.fee), 2)
            for rate in rates
        ]
