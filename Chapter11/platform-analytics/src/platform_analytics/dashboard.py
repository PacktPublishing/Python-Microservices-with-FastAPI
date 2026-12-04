from base64 import b64encode

import polars as pl
from fastapi import FastAPI
from nicegui import ui

from .api import Portal
from .charts import weekly_chart
from .config import ServerSettings


def show(portal: Portal, demanding: int) -> None:
    """Draw the dashboard of the support team.

    Args:
        portal (Portal):
            The precomputed answers to display.

        demanding (int):
            How many demanding families to list at first.
    """
    chart = b64encode(weekly_chart(portal.weekly)).decode()
    scores = portal.scores.with_columns(pl.col("score").round(4))
    ui.label("Platform analytics").classes("text-2xl")
    source = f"data:image/png;base64,{chart}"
    ui.image(source).classes("w-[640px]")
    with ui.row():
        slots = ui.table.from_polars(portal.slots)
        slots.props("dense").mark("slots")
        with ui.column():
            top = scores.head(demanding)
            table = ui.table.from_polars(top)
            table.props("dense").mark("scores")
            ui.slider(
                min=1,
                max=100,
                value=demanding,
                on_change=lambda e: table.update_from_polars(
                    scores.head(int(e.value)),
                ),
            )


def mount_dashboard(
    app: FastAPI,
    settings: ServerSettings,
) -> None:
    """Serve the dashboard at `/dashboard` from the API itself.

    Args:
        app (FastAPI):
            The analytics API, whose state holds the portal.

        settings (ServerSettings):
            How many demanding families to list at first.
    """
    ui.run_with(
        app,
        root=lambda: show(app.state.portal, settings.demanding),
        mount_path="/dashboard",
        title="Platform analytics",
        show_welcome_message=False,
    )
