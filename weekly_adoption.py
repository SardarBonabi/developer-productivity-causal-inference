"""Illustrative adoption panel. Research under review, full code and data proprietary."""
import pandas as pd
from pandas.api.types import is_bool_dtype

from panel_features import first_language_use
from study_calendar import developer_weeks, study_calendar


def weekly_adoption(
    repositories: pd.DataFrame, language_columns: list[str], coverage: pd.DataFrame
) -> pd.DataFrame:
    """Count first uses only for developer-weeks with verified language history.

    A true history_complete flag certifies history through the end of that
    week. Activity coverage alone cannot establish this. An unobserved week
    contributes no row, while a covered week can have zero adoptions.
    """
    panel = developer_weeks(coverage)
    complete = panel.get("history_complete")
    if not is_bool_dtype(complete) or complete.isna().any():
        raise ValueError("Provide an explicit Boolean history_complete flag")
    keys = ["developer", "week"]
    covered = panel.loc[complete, keys]

    # Detect first use before restricting dates so earlier languages stay known.
    uses = first_language_use(repositories, language_columns)
    starts = study_calendar()["week"]
    week = pd.Timedelta(weeks=1)
    start = starts.iloc[0]
    end = starts.iloc[-1] + week
    # Bin only study timestamps. Very old history can establish first use
    # even when subtracting its date from the study start would overflow.
    in_study = uses["created_at"].ge(start) & uses["created_at"].lt(end)
    uses = uses.loc[in_study].copy()
    elapsed = uses["created_at"] - start
    uses["week"] = start + elapsed.dt.floor("7D")
    counts = uses.groupby(keys, observed=True)["new_languages"].sum()
    index = pd.MultiIndex.from_frame(covered)
    return counts.reindex(index, fill_value=0).reset_index()
