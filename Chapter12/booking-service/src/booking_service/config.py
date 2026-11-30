from ipaddress import ip_address

from pydantic import Field, IPvAnyAddress
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PREFIX = "BOOKING_"
COMMON_CONFIG: SettingsConfigDict = {
    "env_file": ".env",
    "extra": "ignore",
    "validate_default": True,
}


class DataSettings(BaseSettings):
    """Size and seed of the simulated platform."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX + "DATA_",
        **COMMON_CONFIG,
    )

    sitters: int = Field(
        1000,
        description="Sitters to simulate.",
        gt=0,
    )
    reservations: int = Field(
        100_000,
        description="Reservations to simulate.",
        ge=0,
    )
    seed: int = Field(
        12,
        description="Seed of the simulation.",
    )


class LatencySettings(BaseSettings):
    """Simulated latency of the service's slow dependencies."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX + "LATENCY_",
        **COMMON_CONFIG,
    )

    store: float = Field(
        0.03,
        description="Seconds each store read takes.",
        ge=0,
    )
    pricing: float = Field(
        0.02,
        description="Seconds each pricing call takes.",
        ge=0,
    )
    notification: float = Field(
        0.5,
        description="Seconds each notification takes.",
        ge=0,
    )


class ServerSettings(BaseSettings):
    """Address the API listens on, and whether it can profile requests."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX + "SERVER_",
        **COMMON_CONFIG,
    )

    host: IPvAnyAddress = Field(
        ip_address("127.0.0.1"),
        description="Address the API listens on.",
    )
    port: int = Field(
        8012,
        description="Port the API listens on.",
        ge=1,
        le=65535,
    )
    profiling: bool = Field(
        False,
        description="Profile requests that ask for it.",
    )


class TelemetrySettings(BaseSettings):
    """Where the service sends its traces."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX + "TELEMETRY_",
        **COMMON_CONFIG,
    )

    console: bool = Field(
        False,
        description="Print every finished span.",
    )


class Settings(BaseSettings):
    """All the settings of the booking service."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        **COMMON_CONFIG,
    )

    data: DataSettings = Field(default_factory=DataSettings)
    latency: LatencySettings = Field(
        default_factory=LatencySettings,
    )
    server: ServerSettings = Field(
        default_factory=ServerSettings,
    )
    telemetry: TelemetrySettings = Field(
        default_factory=TelemetrySettings,
    )
