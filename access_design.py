"""Representative access design. Research under review, full code and data proprietary."""
import pandas as pd
from pandas.api.types import is_bool_dtype

from feature_validation import validate_feature_input
from study_calendar import developer_weeks, study_calendar


def matched_weeks(panel: pd.DataFrame) -> pd.DataFrame:
    """Check the geography of an externally matched developer-week panel.

    Pass the eligible rows for one outcome, with any matching weights and
    controls. Each developer carries a single pre-assigned country.
    """
    rows = developer_weeks(panel)
    countries = {"Italy", "France", "Portugal"}
    if "country" not in rows or not rows["country"].isin(countries).all():
        raise ValueError("Expected Italy, France or Portugal for every row")
    country_counts = rows.groupby("developer", observed=True)["country"].nunique()
    if country_counts.gt(1).any():
        raise ValueError("Country assignment must be stable within developer")
    return rows


def attach_study_calendar(rows: pd.DataFrame) -> pd.DataFrame:
    """Label validated matched weeks for either pooled or event-time terms."""
    generated = {"phase", "event_week", "italy_x_ban", "italy_x_restoration"}
    if generated.intersection(rows):
        raise ValueError("Start with the panel before adding access terms")
    labeled = rows.merge(study_calendar(), on="week", how="left", validate="many_to_one")
    if labeled["event_week"].isna().any():
        raise ValueError("Every matched week must belong to the study calendar")
    return labeled


def access_design(panel: pd.DataFrame) -> pd.DataFrame:
    """Build the two PoissonDiD interactions relative to pre-suspension weeks.

    The inputs describe country-level availability. Individual tool use is
    unobserved. Estimation and inference are outside the sample.
    """
    rows = attach_study_calendar(matched_weeks(panel))
    italy = rows["country"].eq("Italy")
    return rows.assign(
        italy_x_ban=(italy & rows["phase"].eq("suspended")).astype("int8"),
        italy_x_restoration=(italy & rows["phase"].eq("restored")).astype("int8"),
    )


def observed_weeks(panel: pd.DataFrame, outcome: str) -> pd.DataFrame:
    """Select the matched rows that can support one weekly count outcome.

    A combined panel can include developers observed by only one source.
    A zero is an observation. An uncovered count must remain missing.
    For a preselected panel without flags, require complete outcome values.
    """
    rows = matched_weeks(panel)
    coverage = {
        "code_development": "activity_observed",
        "knowledge_sharing": "activity_observed",
        "new_languages": "history_complete",
    }
    if outcome not in rows:
        raise ValueError("Missing the selected outcome column")
    flag = coverage.get(outcome)
    if flag is not None and flag in rows:
        observed = rows[flag]
        if not is_bool_dtype(observed) or observed.isna().any():
            raise ValueError("Outcome coverage must use observed Boolean flags")
        if observed.ne(rows[outcome].notna()).any():
            raise ValueError("Outcome availability disagrees with its coverage flag")
        rows = rows.loc[observed]
    validate_feature_input(rows, ["developer", "week", "country"], [outcome])
    return rows
