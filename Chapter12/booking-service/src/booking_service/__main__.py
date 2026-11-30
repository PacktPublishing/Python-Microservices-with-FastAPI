import asyncio

import httpx2
import uvicorn
from loguru import logger
from pydantic import Field
from pydantic_settings import (
    BaseSettings,
    CliApp,
    CliSubCommand,
    SettingsConfigDict,
)

from booking_service.api import create_app
from booking_service.bench import Report, bench
from booking_service.config import Settings


class Serve(Settings):
    """Serve the booking API."""

    def cli_cmd(self) -> None:
        """Run the subcommand."""
        logger.info("Serving on port {}", self.server.port)
        uvicorn.run(
            create_app(self),
            host=str(self.server.host),
            port=self.server.port,
        )


class Bench(Settings):
    """Benchmark the availability endpoint of a running service."""

    users: int = Field(
        100,
        description="Parents asking at the same time.",
        gt=0,
    )
    requests: int = Field(
        20,
        description="Requests each parent sends.",
        gt=0,
    )

    def cli_cmd(self) -> None:
        """Run the subcommand."""
        report = asyncio.run(self.run())
        logger.info("{}", report)

    async def run(self) -> Report:
        """Run the benchmark against the configured server.

        Returns:
            Report:
                What the run measured.
        """
        url = f"http://{self.server.host}:{self.server.port}"
        limits = httpx2.Limits(max_connections=self.users)
        async with httpx2.AsyncClient(
            base_url=url,
            limits=limits,
            timeout=60,
        ) as client:
            return await bench(
                client,
                self.users,
                self.requests,
            )


class Runner(BaseSettings):
    """Command-line entry point of the booking service."""

    model_config = SettingsConfigDict(
        cli_kebab_case=True,
        cli_enforce_required=True,
    )

    serve: CliSubCommand[Serve]
    bench: CliSubCommand[Bench]

    def cli_cmd(self) -> None:
        """Run the subcommand."""
        CliApp.run_subcommand(self)


def main(args: list[str] | None = None) -> None:
    """Parse the command line, or `args` when given, and run it.

    Args:
        args (list[str] | None):
            Arguments to parse instead of the command line.
    """
    CliApp.run(Runner, cli_args=args)


if __name__ == "__main__":
    main()
