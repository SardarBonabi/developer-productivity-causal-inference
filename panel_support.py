"""Illustrative support checks. Research under review, full code and data proprietary."""
import pandas as pd

from access_design import matched_weeks
from study_calendar import study_calendar


def weekly_support(panel: pd.DataFrame, segment: str | None = None) -> pd.DataFrame:
    """Report observed developer counts by study week and optional baseline segment.

    Supply pre-treatment segment assignments. Zero denotes an empty sample
    cell, never a developer's activity. Presence of both arms is a basic
    support check and cannot establish parallel trends or covariate balance.
    """
    rows = matched_weeks(panel)
    if segment is not None:
        if segment not in rows or rows[segment].isna().any():
            raise ValueError("Expected a segment assignment for every row")
        assignments = rows.groupby("developer", observed=True)[segment].nunique()
        if assignments.gt(1).any():
            raise ValueError("Baseline segment must be stable within developer")

    labels = "all" if segment is None else rows[segment]
    cells = rows[["week"]].assign(segment=labels, italy=rows["country"].eq("Italy"))
    cells["comparison"] = ~cells["italy"]
    keys = ["segment", "week"]
    counts = cells.groupby(keys, observed=True)[["italy", "comparison"]].sum()
    # Include missing weeks even when neither arm has a row in that week.
    grid = pd.MultiIndex.from_product(
        [cells["segment"].unique(), study_calendar()["week"]], names=keys
    )
    counts = counts.reindex(grid, fill_value=0)
    counts["both_arms"] = counts["italy"].gt(0) & counts["comparison"].gt(0)
    return counts.reset_index()
