"""Run the dashboard on its own, without the API.

Run it with `uv run python examples/dashboard.py`, after `simulate` and `train`.
"""

from nicegui import ui

from platform_analytics.api import build_portal
from platform_analytics.config import Settings
from platform_analytics.dashboard import show

settings = Settings()
portal = build_portal(settings)
ui.run(
    lambda: show(portal, settings.server.demanding),
    port=8012,
    show=False,
)
