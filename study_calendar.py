"""Representative event calendar. Research under review, full code and data proprietary."""
import pandas as pd

from feature_time import utc_creation_times


def study_calendar() -> pd.DataFrame:
    """Label the 16 Saturday–Friday weeks, using UTC starts in this sample.

    Event week zero begins the suspension. Restoration starts in week four.
    """
    return pd.DataFrame({
        "week": pd.date_range("2023-02-04", periods=16, freq="W-SAT", tz="UTC"),
        "event_week": range(-8, 8),
        "phase": ["before"] * 8 + ["suspended"] * 4 + ["restored"] * 4,
    })


def developer_weeks(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize existing weekly keys without rounding or creating missing rows."""
    if not frame.columns.is_unique or not {"developer", "week"}.issubset(frame):
        raise ValueError("Expected unique columns including developer and week")
    weeks = utc_creation_times(frame["week"].astype(object))
    if not weeks.isin(study_calendar()["week"]).all():
        raise ValueError("Expected week starts from the study calendar")
    panel = frame.assign(week=weeks)
    if panel["developer"].isna().any() or panel.duplicated(["developer", "week"]).any():
        raise ValueError("Expected one row per identified developer and study week")
    return panel
