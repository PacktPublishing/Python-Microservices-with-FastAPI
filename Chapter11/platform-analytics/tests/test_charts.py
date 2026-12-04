import pytest
from syrupy.assertion import SnapshotAssertion

from platform_analytics.charts import weekly_chart
from platform_analytics.data import Tables
from platform_analytics.exploration import weekly_activity


def test_weekly_chart_is_unchanged(
    tables: Tables,
    png_snapshot: SnapshotAssertion,
) -> None:
    """The chart of the simulated platform matches its snapshot."""
    chart = weekly_chart(weekly_activity(tables.reservations))
    assert chart == png_snapshot, "the chart should not change"


if __name__ == "__main__":
    pytest.main([__file__, "-x", "-s"])
