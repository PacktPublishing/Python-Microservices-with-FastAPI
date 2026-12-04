import typing as ty
from datetime import date, timedelta

import polars as pl

from .data import Tables

FEATURES = [
    "tenure_days",
    "reservations_90d",
    "days_since_last",
    "cancel_rate",
    "avg_rating",
    "complaints_90d",
]
WINDOW = timedelta(days=90)


def latest_day(tables: Tables) -> date:
    """Return the day of the last reservation in the data.

    Args:
        tables (Tables):
            The platform's tables.

    Returns:
        date:
            The last day with a reservation.
    """
    return ty.cast(date, tables.reservations["starts_at"].max())


def parent_features(tables: Tables, as_of: date) -> pl.DataFrame:
    """Describe every active parent with rows dated up to `as_of`.

    Args:
        tables (Tables):
            The platform's tables.

        as_of (date):
            The day the features describe; later rows are ignored.

    Returns:
        pl.DataFrame:
            One row per parent with a reservation in the last 90 days.
    """
    starts_at = pl.col("starts_at")
    since = as_of - WINDOW
    bookings: pl.DataFrame = (
        tables.reservations.filter(starts_at <= as_of)
        .group_by("parent_id")
        .agg(
            (starts_at > since).sum().alias("reservations_90d"),
            (as_of - starts_at.max())
            .dt.total_days()
            .alias("days_since_last"),
            (pl.col("status") == "cancelled")
            .mean()
            .alias("cancel_rate"),
            pl.col("rating").mean().alias("avg_rating"),
        )
        .filter(pl.col("reservations_90d") > 0)
    )
    opened_at = pl.col("opened_at")
    complaints: pl.DataFrame = (
        tables.complaints.filter(
            opened_at.is_between(since, as_of, "right"),
        )
        .group_by("parent_id")
        .agg(pl.len().alias("complaints_90d"))
    )
    signed_up = pl.col("signed_up")
    return (
        bookings.join(complaints, on="parent_id", how="left")
        .join(tables.parents, on="parent_id")
        .with_columns(
            pl.col("complaints_90d").fill_null(0),
            (as_of - signed_up)
            .dt.total_days()
            .alias("tenure_days"),
        )
        .select("parent_id", *FEATURES)
        .sort("parent_id")
    )


def after(
    as_of: date,
    horizon: timedelta,
    column: str,
) -> pl.Expr:
    """Select the rows dated in the horizon that follows `as_of`.

    Args:
        as_of (date):
            The day the features describe.

        horizon (timedelta):
            How long after `as_of` the rows may be dated.

        column (str):
            The date column to compare.

    Returns:
        pl.Expr:
            True for the rows dated after `as_of`, within the horizon.
    """
    until = as_of + horizon
    return pl.col(column).is_between(as_of, until, "right")


def training_set(
    tables: Tables,
    horizon_days: int,
) -> tuple[pl.DataFrame, pl.Series]:
    """Build features before the horizon and labels after it.

    Args:
        tables (Tables):
            The platform's tables.

        horizon_days (int):
            Days after `as_of` in which ratings and complaints count.

    Returns:
        tuple[pl.DataFrame, pl.Series]:
            The features, and whether each family was demanding.
    """
    horizon = timedelta(days=horizon_days)
    as_of = latest_day(tables) - horizon
    features = parent_features(tables, as_of)
    rated_low = pl.col("rating") <= 3
    low = tables.reservations.filter(
        after(as_of, horizon, "starts_at") & rated_low,
    )
    complained = tables.complaints.filter(
        after(as_of, horizon, "opened_at"),
    )
    unhappy = pl.concat(
        [low["parent_id"], complained["parent_id"]],
    )
    demanding = features["parent_id"].is_in(unhappy.implode())
    return features, demanding.alias("demanding")
